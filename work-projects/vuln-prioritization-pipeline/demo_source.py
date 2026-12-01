"""Demo data source: a fake environment that gets patched over several weeks.

Nothing here is real. Hostnames, sites and domains are invented, and the CVE IDs use the
year 2099 so they can't be mistaken for real vulnerabilities. Product names are real only so
the output reads naturally.

The simulation is seeded, so every run produces the same workbooks.
"""
import datetime as dt
import random

import policy

SITES = ["Head Office", "Branch A", "Branch B"]
WORKSTATIONS = [f"WKS-{i:03d}" for i in range(1, 71)]
SERVERS = ["SRV-APP01", "SRV-FILE01", "SRV-SQL01", "SRV-PRINT01", "SRV-WEB01"]
DCS = ["DC-01", "DC-02"]
EXTERNAL = ["www.example.com", "portal.example.com"]
STALE = {"WKS-068", "WKS-069", "WKS-070"}  # offline for weeks: counted, but left out of the waves


def _htype(h):
    return ("Domain Controller" if h in DCS else "Server" if h in SERVERS
            else "Internet-facing" if h in EXTERNAL else "Workstation")


# fix title, product, targets, share of targets affected, first-seen week (0 = before the first run),
# CVEs as (id, CVSS severity, ExPRT, exploit status, KEV, automatable, CVSS, scanner risk score)
CATALOG = [
    ("Update Google Chrome to 131.0.6778.86", "Google Chrome", WORKSTATIONS, .55, 0,
     [("CVE-2099-10001", "HIGH", "CRITICAL", 90, True, True, 8.8, 95),
      ("CVE-2099-10002", "HIGH", "HIGH", 0, False, False, 7.5, 70)]),
    ("Update Microsoft Windows 11 cumulative update (KB-DEMO-01)", "Microsoft Windows 11", WORKSTATIONS, .35, 0,
     [("CVE-2099-10011", "CRITICAL", "CRITICAL", 60, True, False, 9.8, 98),
      ("CVE-2099-10012", "HIGH", "HIGH", 30, False, False, 7.8, 72)]),
    ("Update 7-Zip to 24.09", "7-Zip", WORKSTATIONS, .20, 0,
     [("CVE-2099-10021", "HIGH", "HIGH", 60, False, False, 7.8, 80)]),
    ("Update Adobe Acrobat Reader DC to 24.005", "Adobe Acrobat Reader", WORKSTATIONS, .40, 0,
     [("CVE-2099-10031", "HIGH", "HIGH", 30, False, False, 7.8, 66),
      ("CVE-2099-10032", "MEDIUM", "LOW", 0, False, False, 5.5, 30)]),
    ("Update Zoom Workplace to 6.2.10", "Zoom Workplace", WORKSTATIONS, .15, 0,
     [("CVE-2099-10041", "CRITICAL", "HIGH", 0, False, False, 9.6, 74)]),
    ("Update Mozilla Firefox to 133.0", "Mozilla Firefox", WORKSTATIONS, .12, 0,
     [("CVE-2099-10051", "HIGH", "MEDIUM", 0, False, False, 7.5, 55),
      ("CVE-2099-10052", "MEDIUM", "LOW", 0, False, False, 6.1, 35)]),
    ("Update Microsoft Teams to 24295", "Microsoft Teams", WORKSTATIONS, .25, 0,
     [("CVE-2099-10061", "MEDIUM", "MEDIUM", 0, False, False, 6.5, 40)]),
    ("Update Microsoft Windows Server 2022 cumulative update (KB-DEMO-02)", "Microsoft Windows Server",
     SERVERS + DCS, .80, 0,
     [("CVE-2099-10071", "CRITICAL", "CRITICAL", 60, True, True, 9.8, 98),
      ("CVE-2099-10072", "HIGH", "HIGH", 0, False, False, 8.1, 75)]),
    ("Update Microsoft .NET 8.0 runtime to 8.0.11", "Microsoft .NET", SERVERS, .60, 0,
     [("CVE-2099-10081", "HIGH", "HIGH", 0, False, False, 7.5, 62)]),
    ("Remove Google Chrome (not needed on a server)", "Google Chrome", SERVERS, .40, 0,
     [("CVE-2099-10001", "HIGH", "CRITICAL", 90, True, True, 8.8, 95)]),
    ("Update OpenSSL to 3.0.15", "OpenSSL", SERVERS, .40, 0,
     [("CVE-2099-10091", "MEDIUM", "LOW", 0, False, False, 5.9, 35)]),
    ("Change setting: require SMB signing", "Microsoft Windows", SERVERS + DCS, .90, 0,
     [("CVE-2099-10101", "MEDIUM", "MEDIUM", 0, False, False, 5.3, 40)]),
    ("[Internet] Apache HTTP Server 2.4.58", "Apache HTTP Server", ["www.example.com"], 1, 0,
     [("CVE-2099-10111", "HIGH", "HIGH", 30, False, False, 7.5, 70),
      ("CVE-2099-10112", "MEDIUM", "LOW", 0, False, False, 5.3, 30)]),
    ("[Internet] TLS 1.0 / 1.1 still enabled", "TLS", ["portal.example.com"], 1, 0,
     [("CVE-2099-10121", "MEDIUM", "LOW", 0, False, False, 5.9, 25)]),
    # Arrives mid-demo, like a new Patch Tuesday
    ("Update Microsoft Windows 11 cumulative update (KB-DEMO-03)", "Microsoft Windows 11", WORKSTATIONS, .90, 2,
     [("CVE-2099-10131", "HIGH", "CRITICAL", 0, False, False, 8.8, 85)]),
]

# Chance per week that a host-fix pair gets patched, by tier. Servers and internet-facing get extra attention.
PATCH_RATE = {"P1": .45, "P2": .35, "P3": .20, "P4": .12}


def _tier(htype, cve):
    _id, sev, exprt, exploit, kev, *_ = cve
    probe = dict(htype=htype, sev=sev, exprt=exprt, exploit=exploit, kev=kev)
    return policy.ext_tier(probe) if htype == "Internet-facing" else policy.tier(probe)


def weeks(first_run, n=4):
    """Yield (run_date, findings, hosts) for n weekly runs."""
    rnd = random.Random(42)
    all_hosts = WORKSTATIONS + SERVERS + DCS
    site = {h: SITES[i % len(SITES)] for i, h in enumerate(all_hosts)}
    open_pairs = {}  # (host, fix index) -> first-seen date
    for wk in range(n):
        run = first_run + dt.timedelta(weeks=wk)
        # 1. new findings arrive
        for i, (_fix, _prod, targets, share, start_wk, _cves) in enumerate(CATALOG):
            if start_wk == wk:
                for h in targets:
                    if rnd.random() < share:
                        age = rnd.randint(1, 6) if start_wk else rnd.randint(3, 160)
                        open_pairs[(h, i)] = run - dt.timedelta(days=age)
        # 2. last week's work gets done (not on the first run)
        if wk:
            for (h, i), first in list(open_pairs.items()):
                if first > run - dt.timedelta(days=7) or h in STALE:
                    continue
                worst = min((_tier(_htype(h), c) for c in CATALOG[i][5]), key=policy.ORDER.get)
                rate = PATCH_RATE[worst] + (.15 if _htype(h) != "Workstation" else 0)
                if rnd.random() < rate:
                    del open_pairs[(h, i)]
        # 3. emit findings
        findings = []
        for (h, i), first in sorted(open_pairs.items()):
            fix, product, *_rest, cves = CATALOG[i]
            for cid, sev, exprt, exploit, kev, auto, cvss, frisk in cves:
                findings.append(dict(
                    id=f"{h}:{cid}", aid=f"aid-{h.lower()}", host=h, htype=_htype(h),
                    site="External" if h in EXTERNAL else site[h], cve=cid, product=product,
                    sev=sev, exprt=exprt, exploit=exploit, kev=kev, auto=auto, cvss=cvss, frisk=frisk,
                    first=first, fix=fix, ext=h in EXTERNAL))
        hosts = {f"aid-{h.lower()}": run - dt.timedelta(days=21 if h in STALE else rnd.randint(0, 2))
                 for h in all_hosts}
        yield run, findings, hosts
