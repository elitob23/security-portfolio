---
name: analyst-notebook
description: Record a short analyst notebook entry after an investigation, triage call, vuln prioritization or tuning decision - the user writes their reasoning first, Claude critiques and saves it. Use when the user says "notebook", "log this", "write up what I learned", "add to my notebook", or after an incident-timeline verdict. Also use to review past entries ("what have I learned about X", "quiz me").
---

# Analyst notebook

Purpose: build the user's own judgment, interview stories and runbook library. **The user's thinking comes first.**
Claude coaches and records. Claude doesn't write the reasoning for them.

## Writing an entry
1. Ask the user, in one message, for their short answers to:
   - **What I saw** (the signal: alert, data point, request)
   - **My call and why** (verdict or decision, plus the evidence that tipped it)
   - **What I'd check next time** (the faster path, or the thing they almost missed)
   If they've just done it in this conversation (e.g. an incident-timeline verdict), draft these from *their own words*
   and ask them to confirm. Don't invent reasoning they didn't give.
2. Add a **Coach's notes** section with 2-4 bullets: what was strong, what was missed or assumed, one related
   technique/control to learn (MITRE ID, CIS control or Falcon feature), and an interview angle ("Tell me about a time...").
   Be direct. If their call looks wrong, say so and explain why.
3. Save to `<workspace>/notebook/YYYY-MM-DD-<slug>.md` with this front matter:
   ```
   ---
   date: YYYY-MM-DD
   type: triage | incident | vuln-priority | detection-tuning | hardening | other
   verdict: benign | suspicious | malicious | n/a
   tags: [mitre-tactic, product, host-or-user]
   links: [incidents/....md]   # if an incident-timeline file exists
   ---
   ```
   Body sections: What I saw / My call and why / What I'd check next time / Coach's notes.
4. Add one line to `<workspace>/notebook/README.md` (create it with a short header if missing):
   `- YYYY-MM-DD [type] <title> - <verdict> (file link)`.
5. If the entry confirms a recurring benign pattern, offer (don't do it automatically) to add it to
   `<workspace>/daily-digest/benign_rules.json` and the known-benign memory.

## Reviewing
- "What have I learned about X": grep the notebook and summarize the user's own past conclusions with links.
- "Quiz me": pick a past entry, present only "What I saw", and have them call it again before showing the old answer.
  Do this sometimes for incidents older than 30 days.
