# Risk-Based Vulnerability Prioritization Pipeline

<img width="900" alt="Risk-Based Vulnerability Pipeline banner showing pull findings, tier and score, plan four waves, and track fixes and SLA" src="banner.svg" />

![CrowdStrike Falcon](https://img.shields.io/badge/CrowdStrike-Exposure%20Management-E01F3D?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-FalconPy%20%7C%20openpyxl-3776AB?style=for-the-badge)
![CISA KEV](https://img.shields.io/badge/CISA-KEV-1F3864?style=for-the-badge)
![Excel](https://img.shields.io/badge/Excel-Weekly%20Workbook-217346?style=for-the-badge)

A Python pipeline that turns tens of thousands of open vulnerability findings into a short, ranked, weekly patch plan. It tiers every finding by real-world exploitability and asset importance, gives each tier an SLA, tracks what got fixed and how fast, and writes an Excel workbook every week with the plan split into four waves.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md) · Before this: [the 5,000+ backlog cleanup](../vulnerability-management)

## Situation
Vulnerability Management. After clearing the original critical backlog ([previous project](../vulnerability-management)), the scanner still reported **roughly 30,000 to 75,000 open findings** at any time across 400+ hosts. CVSS alone called thousands of them "Critical", so sorting by severity produced a list nobody could finish.

Without a way to rank them, the risk was spending a week patching findings that would never be exploited while a known-exploited flaw sat on a domain controller.

## Task
Build a repeatable process that answers three questions every week, without manual spreadsheet work:
1. **What actually matters?** Which findings are being exploited in the wild, and on which machines would that hurt most?
2. **What do we do this week?** A plan small enough to finish, in the right order.
3. **Are we getting better?** What got fixed, how fast, and whether it was within SLA.

## Action
- Wrote a Python pipeline against the CrowdStrike Falcon API (FalconPy) that pulls every open, confirmed finding, plus Falcon's external attack surface scan of public sites and IPs
- Designed a **4-tier model** based on exploitability, not CVSS: CISA KEV, CrowdStrike exploit status and ExPRT rating, and whether the host is a server or domain controller
- Set an **SLA per tier** (7 / 30 / 60 / 90 days from first seen) and a **score** to rank findings within a tier
- Grouped findings **by fix** (one patch usually closes many CVEs on many hosts), because that's how the work actually gets done
- Built a **weekly plan in four waves**, each capped so the week stays realistic: internet-facing first, then servers and DCs, then P1 workstations, then the overdue fixes that close the most findings
- Saved a **snapshot every week** so the pipeline can tell what was fixed (gone from the scan while the host is still reporting) and how many days it took
- Added **Owner / Status / Notes** columns that carry forward week to week, and an **Accepted risk** status (reason, approver and review date required) that removes a fix from the overdue counts
- Scheduled it with Windows Task Scheduler: a Friday scorecard for reporting and a Monday work order for the patch week

## Technical Detail

### How it works

```mermaid
flowchart LR
    A[Falcon API<br/>open findings<br/>+ external scan] --> B[Tier<br/>P1-P4]
    B --> C[Score<br/>within tier]
    C --> D[Roll up<br/>by fix]
    D --> E[4 waves<br/>for this week]
    S[(Last week's<br/>snapshot)] --> F[Fixed?<br/>Days to fix?<br/>Within SLA?]
    A --> F
    T[(Last week's<br/>workbook)] --> G[Owner / Status /<br/>Notes carry forward]
    E --> W[Weekly workbook]
    F --> W
    G --> W
```

### Scope
Open, confirmed findings, **minus the ones Falcon has evaluated and marked not exploitable**. Findings still waiting on that evaluation stay in scope until Falcon decides. Falcon's external attack surface scan doesn't run the exploitability check, so internet-facing findings are pulled with their own filter and tiered with their own rule.

### Tiers and SLA
First matching rule wins.

| Tier | SLA | Rule |
|---|---|---|
| **P1** | 7 days | On the CISA KEV catalog, or CrowdStrike exploit status is *actively used* or *easily accessible* |
| **P2** | 30 days | ExPRT rating CRITICAL on any host, or on a server/DC with ExPRT HIGH or a public exploit |
| **P3** | 60 days | ExPRT HIGH, or CVSS CRITICAL, or any finding on a server/DC, or a public exploit |
| **P4** | 90 days | Everything else in scope |
| Internet-facing | by tier | Exploitable, KEV, or High/Critical = P1. Medium = P3. Low = P4 |

CVSS severity only reaches P3 on its own. A "Critical" CVSS score with no exploit and no prediction of one is real, but it isn't this week's problem.

### Score (ranking inside a tier)
Score = the scanner's risk score (0–100) plus:

| Factor | Points | Why |
|---|---|---|
| On CISA KEV | +25 | Confirmed exploited in the wild |
| Exploit status: actively used / easily accessible / available | +20 / +12 / +5 | Threat intel on exploitation |
| ExPRT CRITICAL / HIGH | +10 / +5 | CrowdStrike's prediction of near-term exploitation |
| Domain controller / member server | +20 / +10 | Blast radius |
| SSVC automatable | +5 | Can be exploited at scale with a script |
| Open > 90 days | +5 | A broken patch path that needs attention |
| Internet-facing | +30 | Reachable by anyone |

### The four waves

| Wave | What goes in | Cap | Why this order |
|---|---|---|---|
| 1. Internet-facing | P1 findings on public sites and IPs | 8 fixes | Reachable by anyone. Usually fixed by the web host, ISP or vendor, so it starts with a ticket |
| 2. Servers and DCs | P1/P2 overdue or due this week | none | Biggest blast radius. Needs a maintenance window and a reboot, so it has to be booked early |
| 3. P1 workstations | KEV or actively exploited | 8 fixes | Most of them are browser and OS updates that can be pushed centrally |
| 4. Overdue P2/P3 | The fixes that close the most findings | 5 fixes | The most risk removed per hour of work |

Hosts that haven't reported in 14+ days are left out of the waves (you can't patch a machine that's off) but still counted, and fixes marked **Accepted risk** are listed separately.

### Measuring progress
Each run saves a compressed snapshot of every finding. Next week, a finding that has disappeared **while its host is still reporting** counts as fixed. Requiring the host to still be reporting stops a laptop that went offline from looking like a fix. From that, the workbook shows per tier how many were fixed, the % fixed within SLA, and the average days to fix. A `history.csv` row is added every run and feeds the trend charts.

### The workbook

All screenshots are from **demo mode** (a fake environment, see below). No real data.

**Summary:** where each tier stands, then this week's waves.

<img width="900" alt="Summary sheet with the tier scorecard and this week's plan in four waves" src="screenshots/summary.png" />

**Remediation Plan:** one row per fix. Owner, Status and Notes are typed in and carry forward to next week. *Change* compares with last week.

<img width="900" alt="Remediation Plan sheet, one row per fix with owner, status and notes" src="screenshots/remediation-plan.png" />

**Ranked Findings:** every P1–P3 finding and every overdue P4, with the evidence behind its tier.

<img width="900" alt="Ranked Findings sheet showing tier, score, due date, CVE, ExPRT, exploit status and KEV" src="screenshots/ranked-findings.png" />

**Trend:** open findings by tier, and findings fixed per run.

<img width="440" alt="Line chart of open findings by tier over four weeks" src="screenshots/trend-1.png" /> <img width="440" alt="Bar chart of findings fixed per run" src="screenshots/trend-2.png" />

The workbook also has a **Hosts** sheet (a per-machine checklist) and a **Method** sheet that documents the tiers, weights and waves, so anyone reading it can check why something is ranked where it is. A full demo workbook is in [`sample/`](sample).

### Run it

```bash
pip install -r requirements.txt

# Demo: a fake 77-host environment patched over 4 weeks -> demo-output/
python pipeline.py --demo

# Live: copy .env.example to .env, add a Falcon API client (Vulnerabilities + Hosts read)
python pipeline.py
```

| File | Purpose |
|---|---|
| [`policy.py`](policy.py) | Tiers, SLA, scoring weights, waves and fix tracking. **All the decisions live here** |
| [`falcon_source.py`](falcon_source.py) | Pulls findings and hosts from the CrowdStrike Falcon API |
| [`demo_source.py`](demo_source.py) | Fake environment for demo mode (seeded, so every run is the same) |
| [`workbook.py`](workbook.py) | Builds the Excel workbook |
| [`pipeline.py`](pipeline.py) | Runs it: pull, tier, compare with last week, write workbook, snapshot and history |

The production version I run at work is split into a Friday scorecard and a Monday work order that share the same policy code, plus extra sheets (Windows build end-of-support, reboot and patch-lag checks, a per-server fix list). This repo is a clean rebuild of the vulnerability part, so it runs anywhere and contains nothing from the real environment.

## Result
Measured from the weekly history over the first month of running it:
- **Servers and domain controllers with a P1 finding: 7 → 0**, and it has stayed at 0
- **Internet-facing P1 findings reduced by about 95%**, by sending them to the web host and vendors as Wave 1 every week
- **Overdue P1 findings down by about a third**, with every remaining one assigned to a wave
- **Findings fixed within SLA: 95% → 99%**
- Patching went from "sort by CVSS and start somewhere" to a plan that fits in a week, with a clear reason for every item on it
- Every exception is now an explicit **Accepted risk** with a reason, approver and review date, instead of a finding that just stays open

## Skills Demonstrated
Risk-Based Vulnerability Management, Vulnerability Prioritization (CISA KEV, exploit intelligence, ExPRT, SSVC), CrowdStrike Falcon Exposure Management, Python Automation (FalconPy, openpyxl), API Integration, Security Metrics and SLA Tracking, Patch Management, Attack Surface Management, Reporting for Technical and Non-Technical Audiences

## Notes
- Sanitized. The code is a clean rebuild with no hostnames, IPs, site names, tenant details or credentials. All screenshots and the sample workbook use demo data. CVE IDs in the demo use the year 2099 so they can't be mistaken for real ones.
- Results are rounded or given as before/after changes. No real finding counts by host appear here.
- This is a personal portfolio repository and is not affiliated with or endorsed by CrowdStrike, CISA or Microsoft.
