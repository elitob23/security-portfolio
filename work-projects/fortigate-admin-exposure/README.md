# Firewall Admin Exposure: Found, Closed and Detected

<img width="900" alt="Firewall Admin Exposure banner showing the brute force found, exposed port located, admin access closed and detection rule live timeline" src="banner.svg" />

![CrowdStrike Falcon](https://img.shields.io/badge/CrowdStrike-Next--Gen%20SIEM-E01F3D?style=for-the-badge)
![Fortinet](https://img.shields.io/badge/Fortinet-FortiGate-EE3124?style=for-the-badge)
![CQL](https://img.shields.io/badge/CQL-Detection%20Engineering-A371F7?style=for-the-badge)
![MITRE ATT&CK](https://img.shields.io/badge/MITRE%20ATT%26CK-T1110%20%7C%20T1190-5C6BC0?style=for-the-badge)

Found a FortiGate admin login page exposed to the internet and under constant brute force, proved nobody had gotten in, closed the exposure without breaking anything that depended on that link, and built and tested a detection rule for the one event that would matter: an admin login succeeding from outside.

**Author:** Elias Tobin

[← Back to portfolio home](../../README.md)

## Situation
Detection engineering and attack surface. While inventorying the log sources already flowing into CrowdStrike Falcon Next-Gen SIEM, I found that we were ingesting FortiGate firewall logs but had no detections built on them. The first look at those logs showed **73,048 failed admin logins in one week**, roughly 10,000 a day, against the firewall's web admin page.

The firewall is the edge of the whole network. FortiGate admin interfaces are a well-known target: a successful login, or one of the authentication-bypass vulnerabilities FortiOS has had, gives an attacker full control of the network perimeter.

## Task
1. Find out whether anyone had actually gotten in.
2. Find exactly where the admin page was exposed and close it without breaking anything that relied on that internet link.
3. Build a detection that alerts if an admin ever logs in from the internet, and prove it actually fires.

## Action
- Sized the brute force with CQL: source countries, number of IPs, number of usernames tried, and why each login failed
- Confirmed there were **zero successful admin logins** from outside, then proved that result meant something by doing a test login and confirming success events actually reach the SIEM
- Used local-in traffic logs to find which internet link and port were accepting admin connections. The primary link was already closed. The secondary link was accepting HTTPS admin on a non-standard port
- Before changing anything, checked what traffic actually used the secondary link. It carried a single outbound tunnel from one internal system, which doesn't need admin access on the interface
- Turned off HTTPS administrative access on the exposed interface
- Verified the fix from the logs: failed admin logins dropped to zero, connections to the admin port flipped from accepted to denied, and the dependent tunnel kept running
- Built a scheduled correlation rule in Falcon Next-Gen SIEM that alerts on any successful admin login from a non-private IP
- Tested the rule end to end with a real external login from a mobile hotspot, then tuned it through four versions to remove a false positive and duplicate alerts

## Technical Detail

### Files

| File | Purpose |
|---|---|
| [`admin-login-from-external.cql`](admin-login-from-external.cql) | The production detection rule |
| [`investigation/01-brute-force-by-country.cql`](investigation/01-brute-force-by-country.cql) | Where are the failed logins coming from? |
| [`investigation/02-failure-reasons.cql`](investigation/02-failure-reasons.cql) | Why did they fail, and which usernames are real? |
| [`investigation/03-did-anyone-get-in.cql`](investigation/03-did-anyone-get-in.cql) | Every admin login success and logout, with country |
| [`investigation/04-which-interface-is-exposed.cql`](investigation/04-which-interface-is-exposed.cql) | Which internet link and port accept admin connections? |
| [`investigation/05-what-uses-this-link.cql`](investigation/05-what-uses-this-link.cql) | What depends on that link before you change it? |

### How the investigation went

```mermaid
flowchart LR
    A[73K failed admin logins<br/>in one week] --> B{Did anyone<br/>get in?}
    B -->|0 external successes| C[Test login:<br/>do successes get logged?]
    C -->|Yes| D[Which link and port<br/>are exposed?]
    D --> E[What else uses<br/>that link?]
    E --> F[Turn off HTTPS admin<br/>on that interface]
    F --> G[Verify: failures to 0,<br/>port denied, tunnel OK]
    F --> H[Detection rule<br/>for external success]
```

**1. Sizing the brute force.** The failed logins came from Russia, Kazakhstan, the UK, Singapore, the Netherlands and the US, across hundreds of IPs and more than 30,000 different usernames. The failure reasons showed that almost every name tried didn't exist on the firewall. That pattern is automated spraying of common and leaked usernames, not a targeted attack. It's still dangerous: it only has to work once.

**2. Proving "zero successes" was real.** A query that returns nothing can mean "nothing happened" or "the data isn't there". I logged in internally on purpose and confirmed that the login (logid `0100032001`) and logout (`0100032003`) events both arrived in the SIEM. Only after that did the zero external successes count as evidence.

**3. Finding the exposure.** FortiGate logs traffic aimed at the firewall itself as `local-in` traffic. Grouping it by WAN IP, port and action showed the primary link denied every admin port, while the secondary link *accepted* connections on the HTTPS admin port. The accepted volume matched the brute force volume, which confirmed it was the source.

**4. Changing it safely.** Before turning anything off, I listed every allowed flow through the secondary link. There was exactly one: an internal system's outbound tunnel. Removing admin access from the interface wouldn't touch it. After the change I re-ran the same queries to confirm the result.

### The detection rule

```
#repo=fortinet Vendor.subtype=system Vendor.logid="0100032001"
| !cidr(source.ip, subnet=["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])
| groupBy([observer.name, user.name, source.ip, Vendor.ui],
    function=[count(), min(@timestamp, as=first_seen), max(@timestamp, as=last_seen), collect([Vendor.msg], limit=3)])
```

| | |
|---|---|
| **Severity** | High |
| **Tactic** | TA0001 Initial Access |
| **Techniques** | T1078 Valid Accounts, T1110 Brute Force, T1190 Exploit Public-Facing Application |
| **Data source** | FortiGate system event logs, logid `0100032001` (admin login successful) |
| **Schedule** | Every 15 minutes, 15-minute lookback, ingest time |
| **Status** | Production |

- `cidr()` checks whether an IP is inside a range, and `!` flips it, so only logins from **outside** the private ranges are kept.
- **Loopback is deliberately not excluded.** FortiOS authentication-bypass exploits have logged fake admin logins with spoofed source IPs such as `127.0.0.1`. Excluding loopback "to be tidy" would hide exactly that.
- **No allowlist.** No one has a legitimate reason to log in to the firewall from the internet, so any hit is treated as a likely compromise.
- **Failed logins aren't alerted on.** The brute force produces thousands a day. That's background noise. The success is the signal.

### Testing and tuning

| Version | Change | Why |
|---|---|---|
| v1–v2 | Initial rule with private ranges and loopback excluded | First working version |
| v3 | Stopped excluding loopback. Added a branch for logins through the GUI's built-in CLI console | Exploits spoof loopback addresses |
| v4 | Removed the CLI console branch. Switched to ingest time with lookback equal to the schedule | The console branch fired on my own internal admin work. The spoofed exploit IPs it targeted are non-private, so the main filter already catches them. A 20-minute lookback on a 15-minute schedule alerted on the same login twice |

**Tests run:**
- Internal admin login → correctly ignored ✅
- Internal login through the GUI CLI console → ignored in v4 ✅
- **External login from a mobile hotspot → alert fired on the next scheduled run** ✅
- Backtest over the previous week → zero hits other than the test ✅

### Triage when it fires
1. Confirm with the named admin whether it was them, and from where.
2. If not confirmed, treat it as a compromise: check for new admin accounts and configuration changes since `first_seen`.
3. Block the source IP and rotate the admin credentials.

### Limitations
- **The rule goes quiet if the logs stop.** If the firewall stops sending logs, "no alerts" looks the same as "no attacks". This needs a companion log-source health rule.
- **Some exploits create admin accounts without a login event.** Watching configuration-change logs for new admin accounts is the second layer.
- **Retest after firmware or parser updates.** Log IDs and field names can change.

## Result
- **Removed internet access to the firewall admin page.** Failed admin logins went from about 270 every 30 minutes to **zero**
- In the 4 days after the change, the firewall **denied more than 1 million connection attempts** to the old admin port. The attackers kept trying, and none of it reached the login page
- Confirmed **no unauthorized admin logins** before the fix
- The change caused **no outages**. The one service using that link was checked before and after
- A high-severity detection for external admin logins is **live and verified end to end**, with five reusable investigation queries
- Detections now reach the inbox: an [NG-SIEM email workflow](../soar-automation/ngsiem-detection-email) sends High and Critical detections from this rule, and every other custom rule, as soon as they fire
- This work was the start of a wider NG-SIEM detection buildout built around threats actually seen in our own logs

## Skills Demonstrated
Detection Engineering, CrowdStrike Falcon Next-Gen SIEM, CrowdStrike Query Language (CQL), Fortinet FortiGate, Attack Surface Reduction, Threat Hunting, Log Analysis, Change Validation, MITRE ATT&CK Mapping, Detection Testing and Tuning

## Notes
- Sanitized. No real IP addresses, hostnames, usernames, ISP names, firewall names or dates appear in this document or in the queries. Placeholders are used where an identifier would otherwise appear.
- This is a personal portfolio repository and is not affiliated with or endorsed by CrowdStrike or Fortinet.
