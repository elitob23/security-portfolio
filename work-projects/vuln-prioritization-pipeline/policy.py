"""Prioritization policy: tiers, SLAs, scoring and the weekly wave plan.

Everything that decides *what gets fixed first* lives in this file, so the policy can be
reviewed (and argued about) without reading any API or Excel code.

A finding is a plain dict with these keys:
    id, aid, host, htype, site, cve, product, sev, exprt, exploit, kev, auto,
    cvss, frisk, first (date), fix, ext (bool)
"""
import collections as C
import datetime as dt

# ------------------------------------------------------------------ SLA
# Days from first-seen to fix, per tier.
SLA = {"P1": 7, "P2": 30, "P3": 60, "P4": 90}
TIERS = ("P1", "P2", "P3", "P4")
ORDER = {t: i for i, t in enumerate(TIERS)}

SERVERISH = ("Domain Controller", "Server")
STALE_DAYS = 14          # hosts not seen this long are left out of the waves (can't patch what's offline)

# ------------------------------------------------------------------ scoring weights
# Score = the scanner's own risk score (0-100) + these bonuses. Used to rank inside a tier.
WEIGHTS = [
    # key,          label,                                   points, why
    ("kev",        "On CISA KEV catalog",                      25, "Confirmed exploited in the wild per CISA."),
    ("exp90",      "Exploit status: actively used (90)",       20, "Threat intel sees active exploitation."),
    ("exp60",      "Exploit status: easily accessible (60)",   12, "A weaponized or public exploit kit exists."),
    ("exp30",      "Exploit status: available (30)",            5, "A proof-of-concept exists."),
    ("exprt_crit", "ExPRT rating CRITICAL",                    10, "CrowdStrike's prediction of near-term exploitation."),
    ("exprt_high", "ExPRT rating HIGH",                          5, ""),
    ("dc",         "Host is a Domain Controller",              20, "A compromised DC is the whole AD domain."),
    ("server",     "Host is a member server",                  10, "Shared business service, bigger blast radius."),
    ("auto",       "SSVC automatable = yes",                     5, "Exploitation can be scripted across hosts."),
    ("age90",      "Open > 90 days",                             5, "Past a normal patch cycle: a broken patch path."),
    ("ext",        "Internet-facing (external attack surface scan)", 30, "Reachable by anyone on the internet."),
]
W = {k: pts for k, _, pts, _ in WEIGHTS}

TIER_RULES = [
    ("P1", "On CISA KEV, or exploit status actively used / easily accessible (>= 60)."),
    ("P2", "ExPRT CRITICAL on any host; or on a DC/server with ExPRT HIGH or a public exploit (30)."),
    ("P3", "ExPRT HIGH, or CVSS CRITICAL, or any finding on a DC/server, or a public exploit (30)."),
    ("P4", "Everything else in scope."),
    ("Internet-facing", "Exploitable (>= 30), KEV, or High/Critical = P1. Medium = P3. Low = P4."),
]

# ------------------------------------------------------------------ waves
# Caps keep the week's plan realistic for a small team. Everything else stays on the full plan.
EXT_CAP, WS_P1_CAP, OVERDUE_CAP = 8, 8, 5
WAVES = [
    (1, "Internet-facing", "Public sites and IPs. Usually fixed by the web host, ISP or vendor"),
    (2, "Servers and DCs", "P1/P2 overdue or due this week. Needs a maintenance window and a reboot"),
    (3, "P1 workstations", "KEV or actively exploited, highest score first"),
    (4, "Overdue P2/P3", "The fixes that close the most findings"),
]


def tier(f):
    """Internal findings. First match wins."""
    if f["kev"] or f["exploit"] >= 60:
        return "P1"
    srv = f["htype"] in SERVERISH
    if f["exprt"] == "CRITICAL" or (srv and (f["exprt"] == "HIGH" or f["exploit"] == 30)):
        return "P2"
    if f["exprt"] == "HIGH" or f["sev"] == "CRITICAL" or srv or f["exploit"] == 30:
        return "P3"
    return "P4"


def ext_tier(f):
    """Internet-facing findings. Anything exploitable or High/Critical is P1. Medium/Low external
    findings are mostly web header and TLS hygiene, so they sit lower instead of crowding out real exposure."""
    if f["kev"] or f["exploit"] >= 30 or f["sev"] in ("CRITICAL", "HIGH"):
        return "P1"
    return "P3" if f["sev"] == "MEDIUM" else "P4"


def score(f, days):
    s = f["frisk"] + (W["kev"] if f["kev"] else 0)
    s += {90: W["exp90"], 60: W["exp60"], 30: W["exp30"]}.get(f["exploit"], 0)
    s += {"CRITICAL": W["exprt_crit"], "HIGH": W["exprt_high"]}.get(f["exprt"], 0)
    s += {"Domain Controller": W["dc"], "Server": W["server"]}.get(f["htype"], 0)
    s += (W["auto"] if f.get("auto") else 0) + (W["age90"] if days > 90 else 0)
    s += W["ext"] if f.get("ext") else 0
    return s


def enrich(findings, today, accepted_fixes=(), online_aids=None):
    """Add tier, score, due date and status flags to every finding, in place."""
    week_end = today + dt.timedelta(days=7)
    for f in findings:
        f["days"] = (today - f["first"]).days
        f["tier"] = ext_tier(f) if f.get("ext") else tier(f)
        f["score"] = score(f, f["days"])
        f["due"] = f["first"] + dt.timedelta(days=SLA[f["tier"]])
        f["accepted"] = f["fix"] in accepted_fixes
        f["overdue"] = today > f["due"] and not f["accepted"]
        f["due_week"] = not f["overdue"] and f["due"] <= week_end
        f["srv"] = f["htype"] in SERVERISH
        f["online"] = bool(f.get("ext")) or online_aids is None or f["aid"] in online_aids
    findings.sort(key=lambda f: (ORDER[f["tier"]], -f["score"], -f["exploit"], f["host"]))
    return findings


# ------------------------------------------------------------------ rollups
def by_fix(findings):
    """One row per fix (patch / update), which is how the work actually gets done."""
    fx = C.OrderedDict()
    for f in findings:
        g = fx.setdefault(f["fix"], dict(tier=f["tier"], score=f["score"], n=0, overdue=0, due_week=0,
                                         hosts=set(), cves=set(), servers=set(), kev=set(), due=f["due"],
                                         **{t: 0 for t in TIERS}))
        g["n"] += 1
        g[f["tier"]] += 1
        g["overdue"] += f["overdue"]
        g["due_week"] += f["due_week"]
        g["hosts"].add(f["host"])
        g["cves"].add(f["cve"])
        g["due"] = min(g["due"], f["due"])
        if f["srv"]:
            g["servers"].add(f["host"])
        if f["kev"]:
            g["kev"].add(f["cve"])
        if ORDER[f["tier"]] < ORDER[g["tier"]]:
            g["tier"] = f["tier"]
        g["score"] = max(g["score"], f["score"])
    return sorted(fx.items(), key=lambda kv: (ORDER[kv[1]["tier"]], -(kv[1]["overdue"] > 0), -kv[1]["score"]))


def waves(findings):
    """This week's patch plan: four waves, each capped so the plan fits in a week."""
    def rollup(pred):
        sub = C.OrderedDict()
        for f in findings:
            if f["online"] and not f["accepted"] and pred(f):
                s = sub.setdefault(f["fix"], dict(tier=f["tier"], hosts=set(), n=0, overdue=0, score=f["score"]))
                s["hosts"].add(f["host"])
                s["n"] += 1
                s["overdue"] += f["overdue"]
                s["score"] = max(s["score"], f["score"])
        return sub

    def top(d, key, cap, skip=()):
        return C.OrderedDict(sorted(((k, v) for k, v in d.items() if k not in skip), key=key)[:cap])

    ext = top(rollup(lambda f: f["ext"] and f["tier"] == "P1"), lambda kv: -kv[1]["score"], EXT_CAP)
    srv = rollup(lambda f: f["srv"] and f["tier"] in ("P1", "P2") and (f["overdue"] or f["due_week"]))
    ws = rollup(lambda f: not f["srv"] and not f["ext"] and f["tier"] == "P1")
    ws = top(ws, lambda kv: (-kv[1]["overdue"], -kv[1]["score"]), WS_P1_CAP)
    od = rollup(lambda f: not f["srv"] and not f["ext"] and f["tier"] in ("P2", "P3") and f["overdue"])
    od = top(od, lambda kv: (-kv[1]["overdue"], -kv[1]["n"]), OVERDUE_CAP, skip=ws)
    return [(n, name, why, rows) for (n, name, why), rows in zip(WAVES, (ext, srv, ws, od))]


def fix_speed(prev, findings, live_aids, today):
    """Findings in last week's snapshot that are gone now, on a host that is still reporting, count as fixed.

    Returns per-tier {fixed, within_sla, avg_days}. Days are measured to this run, so they're accurate to
    about a week, which is enough to see whether the SLA is being met.
    """
    cur = {f["id"] for f in findings}
    st = C.defaultdict(lambda: dict(fixed=0, within=0, days=0))
    for fid, (aid, _fix, t, _host, first) in (prev or {}).items():
        if fid in cur or aid not in live_aids:
            continue
        days = (today - dt.date.fromisoformat(first)).days
        st[t]["fixed"] += 1
        st[t]["within"] += days <= SLA[t]
        st[t]["days"] += days
    for v in st.values():
        v["avg"] = round(v["days"] / v["fixed"], 1) if v["fixed"] else None
    return st


def snapshot(findings):
    """What gets saved each week to compare against next week."""
    return {f["id"]: [f["aid"], f["fix"], f["tier"], f["host"], f["first"].isoformat()] for f in findings}
