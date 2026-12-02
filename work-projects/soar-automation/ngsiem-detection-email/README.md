# NG-SIEM Detection: Email Alert

A Falcon Fusion SOAR workflow that emails the security inbox whenever a Next-Gen SIEM detection of High or Critical severity fires. It covers every custom correlation rule at once, so a new rule gets alerting without a new workflow.

**Author:** Elias Tobin

[← Back to SOAR Automation](../README.md) · [← Back to portfolio home](../../../README.md)

Workflow definition: [`ngsiem-detection-email.yaml`](ngsiem-detection-email.yaml)

| | |
|---|---|
| **Platform** | CrowdStrike Falcon Fusion SOAR |
| **Trigger** | Signal → Detection → NG-SIEM Detection (`Investigatable/NGSIEM`) |
| **Filter** | Severity High or Critical (numeric `>= 4`) |
| **Action** | HTML email with the detection's entities and a direct link |
| **Status** | Released and tested against a live detection |

## Situation

After building the [FortiGate admin login detection](../../fortigate-admin-exposure), I found that a correlation rule firing does not email anyone. The notification setting on a correlation rule only sends when the rule fails to run. A detection would appear in the console and sit there until someone looked.

For a rule where any hit could mean a compromised firewall, that gap was not acceptable.

## Approach

Instead of one notification per rule, I built a single workflow on the NG-SIEM detection signal. Every correlation rule produces that signal, so the workflow covers current and future rules. Severity is the control: rules I want to be paged on are set to High, and everything else stays in the console.

```mermaid
flowchart LR
    A[NG-SIEM detection] --> B{Severity >= 4?}
    B -- Yes --> C[Send HTML email]
    B -- No --> D[No-op: record skip]
```

The email includes:

- Detection name, severity, observed time and status
- Source and destination IPs, user names and host names
- Log source vendor and product
- Detection ID and a link straight to the detection in Falcon
- A pointer to the triage steps, which live in each rule's description

## Technical Detail

- **Severity is numeric.** The trigger exposes `Trigger.Detection.Severity` as 1 to 5. The condition compares `>= 4` instead of matching the display name, so a renamed severity label cannot break it.
- **Null-safe fields.** Different rules populate different entity fields. A FortiGate login has a user and IPs but no host, for example. Every optional field uses `data[?'...'].orValue(...)`, so a missing field renders as empty instead of failing the action.
- **Explicit else branch.** Fusion rejects a condition at release if it has no fallthrough. The low-severity path goes to a no-op variable, which also makes skipped runs visible in the execution log.
- **Built as code.** I wrote the workflow in YAML, validated it locally against the Fusion schema, and imported it through the Workflows API, rather than building it by hand in the editor. The definition in this folder is the source of truth.

## Result

- Released and tested end to end on a real FortiGate admin login test from an outside IP. The workflow fired on the High detection and the email arrived about a second after the detection was observed.
- Every NG-SIEM custom rule now has an alert path. Adding email to a new rule means setting its severity, not building a workflow.

## Prerequisites

- Falcon Next-Gen SIEM with at least one correlation rule
- Falcon Fusion SOAR
- The recipient must be a Falcon user or on an approved email domain for the tenant

## Notes

- Related: [Firewall Admin Exposure](../../fortigate-admin-exposure), the first rule this workflow covers.
- Sanitized. The recipient address is a placeholder, and the rule-specific triage text was removed from the email body.
