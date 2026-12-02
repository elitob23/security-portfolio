---
name: incident-timeline
description: Build a fact-only incident timeline for a host, user, alert or Falcon case by pulling live data from the Falcon MCP (alerts, process trees, host details, Identity, cases), then save it as a markdown writeup. Use when the user says "build a timeline", "timeline for <host/user>", "what happened on <host>", "write up this incident/case", or asks for an incident writeup or postmortem for a Falcon alert.
---

# Incident timeline (Falcon)

Goal: a sourced, chronological record of what happened. Gather and order facts. **Don't give a verdict
until the user has made their own call.** They are training their triage judgment, so seeing Claude's answer first defeats the purpose.

## 1. Scope
Get the pivot: host, user, alert ID or case. Default window is 24h before the first alert through now. Widen it if the
evidence points earlier. Say the window you used.

## 2. Gather (read-only)
Use the read-only Falcon MCP server (`falcon-read`). Load each tool schema before calling it, and read any `falcon://` filter guide a tool names.
- **Alerts:** `falcon_search_detections` filtered by host/user and time, then `falcon_get_detection_details`. Severity-null
  `automated-lead-context` records are real signal, so include them. Record parent/grandparent process, cmdline, user, sha256, tactic/technique.
- **Host:** `falcon_get_host_details`: OS, OU, site, last login user, sensor version, first_seen (a new device explains a lot of setup noise).
- **Identity:** `falcon_idp_investigate_entity` for the users involved.
- **Cases:** `falcon_search_cases` / `falcon_get_cases` if a case exists.
- **NG-SIEM:** `falcon_search_ngsiem` through the server that holds NGSIEM:read. Skip it if unavailable and say so.
- **RTR:** only read-only commands, and **ask the user first**, because it opens a live session on their endpoint.

Never call a state-changing tool (closing alerts, containment, exclusions, IOCs) from this skill.

## 3. Check known context
Read the known-benign memory file and `<workspace>/daily-digest/benign_rules.json`.
Tag matching events "known pattern", but still list them in the timeline. A known-benign parent (e.g. the RMM agent)
doesn't clear every child process. Judge the child's behavior on its own.

## 4. Write it
Save to `<workspace>/incidents/YYYY-MM-DD-<host-or-user>.md`:

```
# <Host/user> - <one-line what>      (date, window, status: OPEN - verdict pending)
## Summary of facts        (3-5 bullets, facts only, no conclusions)
## Timeline (local time)
| Time | Source | Actor (user / process) | Event | Evidence (parent > process, cmdline, hash) | Note |
## Entities                (hosts, accounts, IPs, hashes, files)
## Open questions          (what the data can't answer yet, and where to look)
## Analyst verdict         (left blank for the user)
## Claude's assessment     (filled only after the user gives theirs)
```

Give times in local time and keep the UTC times in the evidence. Cite the alert/detection ID for each row.

## 5. Hand off
Show the summary, the timeline table and the open questions in chat, then ask: **"What's your call: benign, suspicious or
malicious, and why?"** After they answer, fill in both verdict sections. Agree or disagree plainly, and name anything they
missed. Then offer `/analyst-notebook` to record what they learned. If they confirm a recurring benign pattern, offer to add
it to `benign_rules.json` and the known-benign memory, but only with their explicit confirmation.

## 6. Closing (only when the user asks)
Re-search for every open alert on the host or user, including the `automated-lead` parent record and related IDP alerts.
Then use the write-enabled server's `falcon_update_detections` to close them, assign to the analyst, add tags, and append a comment in the
format from `<vault>/Playbooks/Alert Closing Note Template.md` (comment under 1,024 characters).
Re-read the alerts afterwards to verify them, and mark the incident file CLOSED.
