# security-portfolio

This is where I keep the security work I'm actually proud of. Industry backed projects, as well as projects I have completed on my own time.

<img width="300" height="300" alt="nxKX671" src="https://github.com/user-attachments/assets/aa85b826-0041-42b3-955b-77938cfe494f" />

## Professional Profile

**Target Focus:** Cybersecurity Analyst / Security Engineering

**Core Competencies:** Identity and Access Management, Vulnerability Management, SIEM (CrowdStrike Falcon Next-Gen SIEM, Wazuh), Endpoint Detection & Response (CrowdStrike Falcon), SOAR / Security Automation (Falcon Fusion), Network Security, Threat Hunting, Scripting (PowerShell, Python), Ethical Hacking (HackTheBox)

**Education:**
- B.S. Cybersecurity & Information Assurance, Western Governors University (WGU)
- Diploma in IT System Administration (With Honors)

**Active Qualifications:** [CCNA](https://www.credly.com/badges/8d46b3aa-948c-4b5d-b7a3-601fb8a5f801/public_url), CompTIA Network+, CompTIA A+

## About This Repo

This repo contains **`work-projects/`**: real security work from my day job. Details are sanitized, but the scope and the outcomes are exactly what happened.

Each project folder includes a full README covering the problem, approach, technical detail, and outcome.

## Work Projects

| Project | Summary | Status |
|---|---|---|
| [Critical Vulnerability Management](work-projects/vulnerability-management) | Remediated known Critical CVEs affecting Microsoft Teams, Zoom, and outdated .NET Frameworks | ✅ Complete |
| [Risk-Based Vulnerability Pipeline](work-projects/vuln-prioritization-pipeline) | Python pipeline on the Falcon API that tiers ~30K+ open findings by real exploitability (CISA KEV, exploit intel, asset type), sets SLAs, and builds a weekly patch plan in four waves. Servers/DCs with a P1 went 7 → 0, SLA met 95% → 99% | ✅ Complete |
| Credential Compromise Containment | Contained a live credential compromise across 300+ endpoints, 5 locations, in under 10 minutes via CrowdStrike Falcon | ✅ Complete |
| [Domain-Wide Password Policy Overhaul](work-projects/password-policy) | Redesigned password policy (15-char minimum) and rolled out via PowerShell & GPO to 300+ accounts | ✅ Complete |
| [JIT Access Model](work-projects/jit-access-model) | Removed all standing local admin and domain admin across 300+ endpoints, replaced with MFA-gated, time-boxed JIT elevation in CrowdStrike Falcon (30–50 requests/week) | ✅ Complete |
| [Firewall Admin Exposure](work-projects/fortigate-admin-exposure) | Found a FortiGate admin page under brute force (73K failed logins in a week), confirmed no one got in, closed the exposure with no outages, and built and tested an NG-SIEM detection for external admin logins | ✅ Complete |
| [Security Triage Playbook](work-projects/security-triage-playbook) | Analyst triage playbooks for the detections I work most: what each alert means, the first three checks, false positive patterns, and the escalation threshold | ✅ Complete |
| [CrowdStrike Query Language (CQL)](work-projects/cql-queries) | CQL Queries for detection engineering, threat hunting, and investigation in CrowdStrike Falcon Next-Gen SIEM | ✅ Complete |
| [SOAR Automation](work-projects/SOAR-Automation) | Falcon Fusion SOAR workflows that automatically triage, notify on, and contain detections, starting with Falcon OverWatch detections | ✅ Complete |
| [Python Scripts](work-projects/python-scripts) | Python scripts for security operations: automation, data pulls from security tools, and investigation support | ✅ Complete |
| [PowerShell Scripts](work-projects/powershell-scripts) | PowerShell scripts for security operations: Active Directory password enforcement and vulnerable software remediation deployed through CrowdStrike RTR | ✅ Complete |

## Contact

- LinkedIn: [Elias Tobin](https://ca.linkedin.com/in/eliastobin)
- Email: elitob23@gmail.com

## License

MIT — see [LICENSE](LICENSE)
