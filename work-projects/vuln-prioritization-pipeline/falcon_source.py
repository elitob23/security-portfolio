"""Live data source: CrowdStrike Falcon Exposure Management (Spotlight) and Hosts APIs.

Needs an API client with read access to Vulnerabilities and Hosts. Credentials come from
environment variables (or a .env file next to this script, see .env.example):
    FALCON_CLIENT_ID, FALCON_CLIENT_SECRET, FALCON_BASE_URL (for example us-1, eu-1)
    EXT_EXCLUDE   optional, comma-separated public hosts/IPs that aren't yours to fix
"""
import datetime as dt
import os
import sys
import time
from pathlib import Path

from falconpy import Hosts, SpotlightVulnerabilities

# Open, confirmed findings, minus the ones Falcon has evaluated and marked NOT exploitable.
# Findings still waiting on that check ('pending') stay in scope until Falcon decides.
SCOPE = "status:['open','reopen']+confidence:'confirmed'+exploitability:['exploitable','pending','error']"
# Falcon's external attack surface scan doesn't run the exploitability check, so it needs its own filter.
EXTERNAL = "status:['open','reopen']+data_providers.provider:'Falcon EASM'"


def _load_dotenv():
    p = Path(__file__).with_name(".env")
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def _call(fn, **kw):
    """Call a FalconPy method with simple backoff on rate limits and server errors."""
    for attempt in range(5):
        r = fn(**kw)
        if r["status_code"] == 200:
            return r
        if r["status_code"] in (401, 403):
            sys.exit(f"Falcon API refused the request ({r['status_code']}). Check the API client's scopes.")
        time.sleep(5 * (attempt + 1))
    sys.exit(f"Falcon API kept failing: {r['status_code']} {r['body'].get('errors')}")


def _finding(v, ext=False):
    h, c = v.get("host_info") or {}, v.get("cve") or {}
    cisa = c.get("cisa_info") or {}
    fix = ((v.get("remediation") or {}).get("entities") or [{}])[0].get("title") or "(no remediation listed)"
    product = (v.get("apps") or [{}])[0].get("product_name_normalized", "")
    if ext:
        fix = f"[Internet] {(v.get('apps') or [{}])[0].get('product_name_version') or v.get('vulnerability_id', '')}"
    return dict(
        id=v["id"], aid=v["aid"], host=h.get("hostname", ""),
        htype="Internet-facing" if ext else h.get("product_type_desc", ""),
        site="External" if ext else h.get("site_name", ""),
        cve=v.get("vulnerability_id", ""), product=product,
        sev=c.get("severity", ""), exprt=c.get("exprt_rating", ""),
        exploit=int(c.get("exploit_status") or 0), kev=bool(cisa.get("is_cisa_kev")),
        auto=(cisa.get("ssvc") or {}).get("automatable") == "yes",
        cvss=c.get("base_score"), frisk=int(v.get("risk_score") or 0),
        first=dt.date.fromisoformat(v["created_timestamp"][:10]), fix=fix, ext=ext,
    )


def _pull(api, fql, ext=False, exclude=()):
    out, after = [], None
    while True:
        r = _call(api.query_vulnerabilities_combined, filter=fql, limit=1000, after=after,
                  facet=["cve", "host_info", "remediation"])
        res = r["body"].get("resources") or []
        out += [_finding(v, ext) for v in res if (v.get("host_info") or {}).get("hostname") not in exclude]
        after = r["body"]["meta"].get("pagination", {}).get("after")
        print(f"  {'external' if ext else 'internal'} findings: {len(out):,}", flush=True)
        if not res or not after:
            return out


def _hosts(api):
    ids, offset = [], None
    while True:
        r = _call(api.query_devices_by_filter_scroll, limit=5000, offset=offset)
        ids += r["body"]["resources"] or []
        pag = r["body"]["meta"]["pagination"]
        offset = pag.get("offset")
        if not r["body"]["resources"] or len(ids) >= (pag.get("total") or 0):
            break
    hosts = []
    for i in range(0, len(ids), 500):
        hosts += _call(api.get_device_details, ids=ids[i:i + 500])["body"]["resources"] or []
    return hosts


def load(today):
    """Return (findings, hosts) where hosts maps aid -> last_seen date."""
    _load_dotenv()
    try:
        kw = dict(client_id=os.environ["FALCON_CLIENT_ID"], client_secret=os.environ["FALCON_CLIENT_SECRET"],
                  base_url=os.environ.get("FALCON_BASE_URL", "us-1"))
    except KeyError:
        sys.exit("Set FALCON_CLIENT_ID and FALCON_CLIENT_SECRET (or run with --demo).")
    exclude = {x.strip() for x in os.environ.get("EXT_EXCLUDE", "").split(",") if x.strip()}
    spot = SpotlightVulnerabilities(**kw)
    findings = _pull(spot, SCOPE) + _pull(spot, EXTERNAL, ext=True, exclude=exclude)
    hosts = {h["device_id"]: dt.date.fromisoformat(h["last_seen"][:10])
             for h in _hosts(Hosts(**kw)) if h.get("last_seen")}
    return findings, hosts
