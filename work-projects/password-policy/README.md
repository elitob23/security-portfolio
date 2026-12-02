# 300+ User Domain-Wide Password Policy Overhaul

<img width="900" alt="Domain-Wide Password Policy banner showing the move from 10 characters with 90-day rotation to a 15-character minimum with no forced expiry" src="banner.svg" />

![Active Directory](https://img.shields.io/badge/Active%20Directory-Group%20Policy-0A4A8C?style=for-the-badge)
![PowerShell](https://img.shields.io/badge/PowerShell-Rollout-5391FE?style=for-the-badge)
![NIST](https://img.shields.io/badge/NIST-800--63B-2E7D32?style=for-the-badge)

Moved 300+ user accounts from a 10-character, 90-day-rotation password policy to a 15-character minimum with no forced expiry, in line with NIST 800-63B, and forced the change domain-wide with PowerShell in a single overnight rollout.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

## Situation
Identity and Access Management. The existing password policy (10 characters, 90-day rotation) left the environment exposed to credential-based attacks across 300+ user accounts.

## Task
Owned the project end to end: policy design, technical rollout, and communication to end users.

## Action
- Researched the OUs and accounts that needed to be excluded from the new policy
- Modified the Default Domain Policy: 15-character minimum, and removed forced periodic expiration (aligned to NIST 800-63B guidance)
- Built user-facing guidance on creating passphrases and provided wordlists
- Set a rollout date and notified users in advance
- Built a PowerShell script to force password changes domain-wide: [`passwordchange.ps1`](../powershell-scripts/password-change/passwordchange.ps1)

## Technical Detail
The script targets a scoped OU (`Get-ADUser -SearchBase`, subtree scope) with layered exclusion logic:
- a static excluded-OU list, checked by distinguished name matching
- a static excluded-user list
- an optional excluded-group list, flattened recursively with `Get-ADGroupMember`

All three are merged into a single exclusion set before the target population is filtered.

For each in-scope user, the script checks for a `PasswordNeverExpires` conflict (which would silently block the forced change) and clears it before setting `ChangePasswordAtLogon`. Every action is logged to an in-memory object and exported to a timestamped CSV (username, DN, whether `NeverExpires` was cleared, and change-flag status) for audit purposes.

It then triggers a delta Entra ID sync (`Start-ADSyncSyncCycle`) immediately, closing the on-prem/cloud sync gap instead of waiting for the default schedule.

## Result
- Deployed the GPO and the script with **zero execution errors**
- Ran the rollout at 11 pm to avoid business impact
- **300+ accounts** changed successfully, with 20+ excluded as planned
- **No help desk tickets** related to lockouts

## Skills Demonstrated
PowerShell scripting, Active Directory and Group Policy, Identity and Access Management, NIST password guidance, change management

## Notes
- Related: [Just-In-Time Privileged Access](../jit-access-model), the other half of the identity work.
- Sanitized. No real OU paths, usernames or domains appear in this document or the script.
