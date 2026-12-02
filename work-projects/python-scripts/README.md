# python-scripts

<img width="900" alt="Python Scripts banner listing the scripts in this folder" src="banner.svg" />

A working collection of Python scripts I've written for security operations work: automating repetitive tasks, pulling and shaping data from security tools, and supporting investigations.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

## Contents

- [Purpose](#purpose)
- [Script Index](#script-index)
- [Structure](#structure)
- [Script File Format](#script-file-format)
- [Getting Started](#getting-started)
- [Notes](#notes)
- [Related Projects](#related-projects)

## Purpose

This folder exists to:

- Keep reusable scripts under version control instead of scattered across machines
- Document what each script does, what it needs, and how to run it safely
- Show the automation side of my security work alongside the PowerShell and CQL in the rest of this repo

## Script Index

| Script | Summary | Category | Status |
|---|---|---|---|
| [portscanner.py](port-scanner/portscanner.py) | Multithreaded TCP port scanner that lists open ports and their common service names. Standard library only. See the [README](port-scanner/README.md) for usage and [howitworks.txt](port-scanner/howitworks.txt) for a line-by-line walkthrough | Utilities | ✅ Completed |
| [passwordgenerator.py](password-generator/passwordgenerator.py) | Builds readable 15-16 character passwords for new user accounts and copies the result to the clipboard. Standard library only. See the [README](password-generator/README.md) for the format and strength notes | Automation | ✅ Completed |
| [ipautoscan.py](ip-auto-scan/ipautoscan.py) | Desktop lookup window that checks a typed IP address against the AbuseIPDB API and reports its abuse score, report count and owning network. Needs `requests` and an API key. See the [README](ip-auto-scan/README.md) for setup and [howitworks.txt](ip-auto-scan/howitworks.txt) for a line-by-line walkthrough | Incident Response | ✅ Completed |

**Categories:** Automation · Detection & Hunting · Incident Response · Vulnerability Management · Reporting · Utilities

**Status key:** 🚧 Draft = work in progress · ✅ Completed = finished and used

## Structure

Each script lives in its own subfolder, with its own README and `requirements.txt` so it can be used on its own:

```text
python-scripts/
├── README.md                 This index
├── requirements.txt          Shared dependencies for every script here
├── ip-auto-scan/
│   ├── README.md
│   ├── ipautoscan.py
│   ├── howitworks.txt        Line-by-line walkthrough
│   └── requirements.txt
├── password-generator/
│   ├── README.md
│   ├── passwordgenerator.py
│   ├── words.txt
│   └── requirements.txt
└── port-scanner/
    ├── README.md
    ├── portscanner.py
    ├── howitworks.txt        Line-by-line walkthrough
    └── requirements.txt
```

The larger pipelines live with the projects they belong to, for example the [Risk-Based Vulnerability Pipeline](../vuln-prioritization-pipeline) and the [AI Usage Dashboard](../cql-queries/ai-usage-dashboard) build script.

## Script File Format

Every script starts with a docstring header so it can be understood without opening this README:

```python
"""
Name:         Short descriptive title
Purpose:      What problem this script solves
Inputs:       Files, API data, or arguments it expects
Outputs:      What it produces (report, CSV, console output, action taken)
Requirements: Python version, third-party packages, API scopes or permissions
Usage:        python script-name.py --example-arg value
Status:       Draft | Tested | Production
"""
```

## Getting Started

**Prerequisites:** Python 3.10+

```bash
# Clone the repo and move into this folder
git clone <repo-url>
cd security-portfolio/work-projects/python-scripts

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Show a script's options
python script-name.py --help
```

Credentials and API keys are never hardcoded. Scripts that need them read from environment variables or a local config file that is excluded from version control.

## Notes

- All scripts are sanitized. No hostnames, usernames, IP addresses, domains, API keys, or other environment-specific identifiers are included. Placeholder values are used where an identifier would otherwise appear.
- Scripts that take action on systems (isolation, remediation, account changes) should be tested in a lab before production use.
- These scripts are provided as-is for reference. Review and adapt them to your own environment before running them.

## Related Projects

- [PowerShell Scripts](../powershell-scripts): the PowerShell side of my security tooling
- [Critical Vulnerability Management](../vulnerability-management): PowerShell remediation scripts deployed through CrowdStrike RTR
- [Domain-Wide Password Policy Overhaul](../password-policy): PowerShell and GPO rollout
- [CrowdStrike Query Language (CQL)](../cql-queries): detection and hunting queries
- [SOAR Automation](../soar-automation): security orchestration and automated response workflows
- [Security Triage Playbook](../security-triage-playbook): the triage process these tools support
