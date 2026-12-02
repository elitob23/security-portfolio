# Claude Code Skills for Security Operations

<img width="900" alt="Claude Code Skills banner showing the flow from live Falcon data to a sourced timeline, the analyst's verdict, and a notebook entry" src="banner.svg" />

![Claude Code](https://img.shields.io/badge/Claude%20Code-Skills-D97757?style=for-the-badge)
![CrowdStrike Falcon](https://img.shields.io/badge/CrowdStrike-Falcon%20MCP-E01F3D?style=for-the-badge)

Two custom skills for Claude Code that I use for incident investigation. One builds a sourced incident timeline from live CrowdStrike Falcon data. The other records what I learned from each investigation. Both are written so the AI does the data gathering and I still make the call.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

| Skill | What it does |
|---|---|
| [`incident-timeline`](skills/incident-timeline/SKILL.md) | Pulls alerts, process trees, host details, identity context and cases for a host, user or alert, and writes a chronological, cited timeline. It withholds its own verdict until I give mine |
| [`analyst-notebook`](skills/analyst-notebook/SKILL.md) | Records a short entry after an investigation: what I saw, my call and why, what I'd check next time, and coaching notes. It can quiz me on past entries |

## Situation

Much of an investigation goes to the same mechanical steps every time: search the alerts, open the process tree, look up the host, check the user in Identity Protection, and line it all up by time. That work is necessary but it isn't where the judgment is.

AI assistants can do those steps quickly, but the obvious way to use one creates a different problem. If it gathers the data and also gives the answer, the analyst stops forming their own view. For someone building triage skill, that is the wrong trade.

## What a Skill Is

A Claude Code skill is a folder with a `SKILL.md` file. The front matter holds a name and a description, and Claude Code uses the description to decide when the skill applies. The body is the procedure Claude follows once it loads. Skills are plain Markdown, so they can be reviewed, versioned and shared like any other runbook.

These skills call CrowdStrike Falcon through its MCP (Model Context Protocol) server, which exposes Falcon API operations as tools Claude can call.

## Design

**Facts first, verdict last.** `incident-timeline` gathers and orders evidence, cites the alert or detection ID on every row, and lists open questions. It then stops and asks for my verdict: benign, suspicious or malicious, and why. Only after I answer does it fill in its own assessment and point out anything I missed.

**Read-only by default.** I run two Falcon MCP connections with separate API clients: one with read-only scopes and one that can change state. The timeline skill gathers data only through the read-only connection. Closing alerts happens only when I ask for it, through the write connection, with a standard closing note.

**Ask before touching an endpoint.** Real Time Response opens a live session on a user's machine, so the skill must ask before running even read-only RTR commands.

**Known patterns are labeled, not hidden.** Events that match a confirmed benign rule are tagged as a known pattern but still appear in the timeline. A trusted parent process doesn't clear everything it spawns, so each child process is judged on its own.

**The notebook is mine, not the model's.** `analyst-notebook` asks for my reasoning first and won't make up reasoning I didn't give. Its coaching notes name what was strong, what I assumed, one related technique or control to study, and an interview angle. "Quiz me" shows an old case without the answer and has me call it again.

```mermaid
flowchart LR
    A[Alert, host or user] --> B[incident-timeline<br/>gathers live Falcon data]
    B --> C[Cited timeline<br/>and open questions]
    C --> D{My verdict}
    D --> E[Claude's assessment<br/>and gaps]
    E --> F[analyst-notebook<br/>my reasoning plus coaching]
    F -. confirmed benign pattern .-> G[Benign rules<br/>used by the daily digest]
```

## Example Output

An `incident-timeline` file follows this shape. The values below are illustrative.

```text
# WS-0142 - Unsigned binary launched from a browser download    (2026-11-14, 24h window, OPEN - verdict pending)

## Summary of facts
- 1 High alert (Machine Learning) and 1 automated-lead record on WS-0142
- Binary was written to Downloads 40 seconds before it ran; parent is chrome.exe
- No network connections from the binary after launch; no persistence found

## Timeline (local time)
| Time     | Source  | Actor            | Event                      | Evidence                                  | Note |
|----------|---------|------------------|----------------------------|-------------------------------------------|------|
| 09:12:04 | Alert A | user01 / chrome  | File written to Downloads  | sha256 3f1c..., alert ID ...:a1b2         |      |
| 09:12:44 | Alert A | user01 / setup   | Process blocked by sensor  | chrome.exe > setup.exe, cmdline ...       |      |

## Open questions
- Where did the download come from? Check DNS and proxy logs for 09:11-09:13.

## Analyst verdict
## Claude's assessment
```

## Result

- Investigations start from a complete, cited timeline instead of a blank page, which cuts the time spent on mechanical lookups.
- Every verdict is recorded with my reasoning, so the notebook doubles as a searchable runbook and a set of real examples for interviews.
- Confirmed benign patterns from investigations feed the rules a daily alert digest uses to group known noise.

## Skills Demonstrated

AI-assisted security operations, prompt and workflow design, CrowdStrike Falcon (Insight, Identity Protection, Next-Gen SIEM, RTR), least-privilege API design, incident documentation

## Notes

- Paths are written as `<workspace>` and `<vault>` placeholders. Point them at your own folders before use.
- Sanitized. No hostnames, usernames, tenant IDs or internal paths appear in the skill files.
