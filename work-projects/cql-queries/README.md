# CQL Library

<img width="900" alt="CrowdStrike Query Language banner listing the queries in this folder" src="banner.svg" />

![CrowdStrike Falcon](https://img.shields.io/badge/CrowdStrike-Next--Gen%20SIEM-E01F3D?style=for-the-badge)
![CQL](https://img.shields.io/badge/CQL-Detection%20%26%20Hunting-A371F7?style=for-the-badge)

CrowdStrike Query Language (CQL) queries I use for detection engineering, threat hunting and investigation in CrowdStrike Falcon Next-Gen SIEM. Each one has its own folder with a README covering what it finds, how it works and how to read the results.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

## Query Index

### Detections
Scheduled searches and correlation rules for Falcon NG-SIEM.

| Query | What it catches | ATT&CK |
|---|---|---|
| [ClickFix Detection](clickfix-detection) | A shell or LOLBin launched by a browser, Office app or Explorer, labeled with the ClickFix pattern it matches. Includes 5 investigation queries | T1204.004 |
| [Privilege Escalation](privesc-detection) | A remote logon, then a non-elevated shell, then an elevated shell as a different user on the same host | T1548 |
| [FortiGate Admin Login from Outside](../fortigate-admin-exposure) | Any successful firewall admin login from an internet IP. Lives with its project write-up | T1078, T1190 |

### Hunting & Inventory
Ad-hoc questions answered from data the Falcon sensor already collects.

| Query | What it answers |
|---|---|
| [AI Usage](ai-usage) | Which users and hosts are reaching generative AI services, from DNS telemetry |
| [ShieldBreak Hosts](shieldbreak-hosts) | Which endpoints are exposed to a newly announced CVE, with the context to prioritize them |
| [Windows 11 24H2](w11-24h2) | Which endpoints are already on Windows 11 24H2 (build 26100) |

### Parsers
Falcon NG-SIEM parsers that turn third-party logs into searchable ECS fields.

| Parser | What it parses |
|---|---|
| [Aruba Instant On Switches](aruba-instant-on-parser) | Syslog from HPE Aruba Instant On 1930/1960 switches: admin logins with user, source IP and outcome, config changes, and port events |

### Dashboards
| Dashboard | What it shows |
|---|---|
| [AI Usage Dashboard](ai-usage-dashboard) | A six-widget NG-SIEM dashboard of generative AI and local model use over 30 days, built from CQL and created through the API |

## Structure

```text
cql-queries/
├── README.md                 This index
├── <query-name>/
│   ├── README.md             What it finds, how it works, how to read the results
│   ├── <query>.cql           The query itself
│   ├── <parser>.yaml         Parser definition with test cases (parsers)
│   ├── howitworks.txt        Block-by-block walkthrough (larger queries)
│   └── investigation/        Follow-up queries for an alert (detections)
```

Folders and files are named in lowercase with hyphens.

## Query File Format

Every query starts with a comment header so it can be understood without the surrounding context:

```
// Name:        Short descriptive title
// Purpose:     What this query detects or answers
// Data source: Event type / repository / index
// ATT&CK:      Technique ID and name, if applicable
// Severity:    Informational | Low | Medium | High
// FP notes:    Known benign patterns and how they're filtered
// Status:      Draft | Tested | Production

<query body>
```

## Usage

Queries are written for Falcon NG-SIEM and assume the event fields and repositories available there. Time ranges aren't hardcoded. Set them at search time, unless the query depends on a specific window, in which case it's noted in the header.

Field names and data availability vary by sensor version, ingested data sources and platform (Windows / macOS / Linux). Test before relying on any query.

## Notes

- All queries are sanitized. No hostnames, usernames, IP addresses, domains or other environment-specific identifiers are included. Placeholders are used where an identifier would otherwise appear.
- This is a personal reference repository and is not affiliated with or endorsed by CrowdStrike.
