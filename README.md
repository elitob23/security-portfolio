# Elias Tobin

<img align="right" width="150" alt="Avatar" src="https://github.com/user-attachments/assets/aa85b826-0041-42b3-955b-77938cfe494f" />

**Cybersecurity Analyst | Security Engineering**

This repository documents security projects from my current role. Each write-up covers the problem, the approach, the technical detail and the outcome. All environment details have been removed, but the scope and results are accurate.

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Elias%20Tobin-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://ca.linkedin.com/in/eliastobin)
[![Email](https://img.shields.io/badge/Email-elias.tobin%40zarperions.com-555?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJ3aGl0ZSIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxyZWN0IHg9IjIiIHk9IjQiIHdpZHRoPSIyMCIgaGVpZ2h0PSIxNiIgcng9IjIiLz48cGF0aCBkPSJtMjIgNy0xMCA2TDIgNyIvPjwvc3ZnPg%3D%3D)](mailto:elias.tobin@zarperions.com)
[![CCNA](https://img.shields.io/badge/Cisco-CCNA-1BA0D7?style=flat-square&logo=cisco&logoColor=white)](https://www.credly.com/badges/8d46b3aa-948c-4b5d-b7a3-601fb8a5f801/public_url)

<br clear="right"/>

## Featured Projects

**[Risk-Based Vulnerability Pipeline](work-projects/vuln-prioritization-pipeline)**
A Python pipeline built on the CrowdStrike Falcon API that ranks 30,000+ open findings by real-world exploitability and produces a weekly patch plan. Servers and domain controllers with a P1 finding went from 7 to 0, and fixes completed within SLA rose from 95% to 99%.

**[Just-In-Time Privileged Access](work-projects/jit-access-model)**
Removed all standing local admin and domain admin rights across 300+ endpoints and replaced them with MFA-gated, time-limited elevation in CrowdStrike Falcon.

**[Firewall Admin Exposure](work-projects/fortigate-admin-exposure)**
Identified a firewall admin page receiving 73,000 brute-force attempts per week, confirmed no successful logins, closed the exposure without downtime, and built a tested detection for external admin logins.

## Projects by Domain

### Vulnerability Management
| Project | Description |
|---|---|
| [Vulnerability Backlog Remediation](work-projects/vulnerability-management) | Remediated a backlog of 5,000+ critical and high CVEs (Teams, Zoom, .NET, Office 2007) using PowerShell deployed through CrowdStrike RTR |
| [Risk-Based Vulnerability Pipeline](work-projects/vuln-prioritization-pipeline) | Ongoing prioritization using CISA KEV and exploit intelligence, with SLAs, weekly patch waves and remediation tracking |

### Identity and Access Management
| Project | Description |
|---|---|
| [Just-In-Time Privileged Access](work-projects/jit-access-model) | Zero standing admin rights. Users request elevation in Teams and verify with Entra ID MFA, and access is revoked automatically when the window ends |
| [Password Policy Overhaul](work-projects/password-policy) | Moved 300+ accounts to a 15-character minimum with no forced expiry, in line with NIST 800-63B, using GPO and PowerShell |

### Detection Engineering and Threat Hunting
| Project | Description |
|---|---|
| [Firewall Admin Exposure](work-projects/fortigate-admin-exposure) | Investigated and closed an exposed firewall admin interface, then built and tested a detection rule for external admin logins |
| [CQL Library](work-projects/cql-queries) | Detection rules, hunting queries and an NG-SIEM dashboard written in CrowdStrike Query Language, including ClickFix and privilege escalation detections |
| [Aruba Instant On Parser](work-projects/cql-queries/aruba-instant-on-parser) | NG-SIEM parser that maps Aruba Instant On switch syslog to ECS fields, so switch admin logins and config changes can be searched and alerted on |

### Security Operations and Automation
| Project | Description |
|---|---|
| [Security Triage Playbooks](work-projects/security-triage-playbook) | Triage procedures for common detections: what the alert means, initial checks, known false positives and escalation criteria |
| [SOAR Automation](work-projects/soar-automation) | Falcon Fusion SOAR workflows that triage, notify on and contain detections automatically, including email alerting for every NG-SIEM custom rule |
| [Claude Code Skills](work-projects/claude-code-skills) | Custom AI skills that build cited incident timelines from live Falcon data, hold back their verdict until the analyst gives one, and record lessons in an analyst notebook |

### Scripts and Tools
| Project | Description |
|---|---|
| [PowerShell Scripts](work-projects/powershell-scripts) | Vulnerable software removal deployed through RTR, and Active Directory password enforcement |
| [Python Scripts](work-projects/python-scripts) | IP reputation lookup and a password generator for new accounts, both in daily use |

## Technical Skills

| Area | Tools and Skills |
|---|---|
| EDR / XDR | CrowdStrike Falcon (Insight, Identity Protection, Exposure Management, Real-Time Response) |
| SIEM and Detection | Falcon Next-Gen SIEM, CQL, Wazuh, MITRE ATT&CK, threat hunting |
| Automation | Falcon Fusion SOAR, Python (FalconPy, openpyxl), PowerShell |
| AI Tooling | Claude Code skills, Model Context Protocol (Falcon MCP) |
| Identity | Active Directory, Group Policy, Microsoft Entra ID, LAPS, just-in-time access |
| Vulnerability Management | Risk-based prioritization (CISA KEV, ExPRT, SSVC), SLA tracking, patch deployment |
| Networking | Fortinet FortiGate, Cisco, TCP/IP |
| Offensive Security | HackTheBox |

## Education and Certifications

- B.S. Cybersecurity and Information Assurance, Western Governors University (WGU)
- Diploma in IT System Administration, with Honors
- [CCNA](https://www.credly.com/badges/8d46b3aa-948c-4b5d-b7a3-601fb8a5f801/public_url), CompTIA Network+, CompTIA A+

## Repository Structure

```text
work-projects/
├── vulnerability-management/       Vulnerability backlog remediation
├── vuln-prioritization-pipeline/   Risk-based weekly patch plan (Python)
├── jit-access-model/               Just-in-time privileged access
├── password-policy/                Domain-wide password policy
├── fortigate-admin-exposure/       Firewall exposure and detection rule
├── cql-queries/                    CQL detections, hunting queries, a parser and a dashboard
├── security-triage-playbook/       Alert triage playbooks
├── soar-automation/                Falcon Fusion SOAR workflows
├── claude-code-skills/             AI-assisted investigation skills
├── powershell-scripts/             PowerShell scripts
└── python-scripts/                 Python security tools
archive/                            Earlier learning projects
```

Project write-ups follow a consistent format: Situation, Task, Action, Technical Detail, Result and Skills. The query and script folders each have an index page linking to every item.

All hostnames, usernames, IP addresses, domains, tenant details and credentials have been removed or replaced with placeholders.

## License

[MIT](LICENSE). This is a personal portfolio and is not affiliated with or endorsed by any vendor mentioned.
