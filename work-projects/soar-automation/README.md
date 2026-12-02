# SOAR Automation

<img width="900" alt="SOAR Automation banner showing the automated OverWatch detection, triage, notification, and containment flow" src="banner.svg" />

CrowdStrike Falcon Fusion SOAR workflows I've built to automate detection response: moving detections into triage, notifying analysts, and containing hosts when it's safe to do so.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

## Workflows

| Workflow | Summary | Trigger | Status |
|---|---|---|---|
| [Falcon OverWatch Detection: Notification & Remediation](falcon-overwatch-detection) | Triages, notifies on, and contains detections attributed to Falcon OverWatch across EPP, IDP, and OverWatch generic detections | Signal → Detection | Complete |
| [NG-SIEM Detection: Email Alert](ngsiem-detection-email) | Emails the security inbox when any Next-Gen SIEM detection of High or Critical severity fires, covering every custom correlation rule | Signal → NG-SIEM Detection | Complete |

## Structure

Each workflow lives in its own folder with a README covering its purpose, trigger and filter, branching logic, actions, and prerequisites.
