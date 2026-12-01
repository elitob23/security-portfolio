"""Weekly risk-based vulnerability remediation plan.

Pulls open findings, tiers and scores them, compares with last week, works out what was fixed
and how fast, and writes an Excel workbook with this week's patch plan in four waves.

Usage:
    python pipeline.py --demo                 # fake environment, 4 weekly runs -> demo-output/
    python pipeline.py                        # live, from CrowdStrike Falcon -> output/
    python pipeline.py --date 2026-01-05      # live, with a different run date
"""
import argparse
import csv
import datetime as dt
import gzip
import json
import shutil
from pathlib import Path

import policy
import workbook

HERE = Path(__file__).resolve().parent


def latest(folder, pattern, before):
    """Most recent file matching pattern whose name starts with a date before `before`."""
    files = sorted(p for p in folder.glob(pattern) if p.name[:10] < before.isoformat())
    return files[-1] if files else None


def history_row(today, findings, speed):
    """speed is None on the first run (nothing to compare with)."""
    tiers = {t: [f for f in findings if f["tier"] == t] for t in policy.TIERS}
    fixed = sum(v["fixed"] for v in (speed or {}).values())
    within = sum(v["within"] for v in (speed or {}).values())
    return {
        "date": today.isoformat(),
        "open": len(findings),
        **{t.lower(): len(v) for t, v in tiers.items()},
        "overdue": sum(f["overdue"] for f in findings),
        "overdue_p1": sum(f["overdue"] for f in tiers["P1"]),
        "servers_with_p1": len({f["host"] for f in tiers["P1"] if f["srv"]}),
        "internet_p1": sum(f["ext"] for f in tiers["P1"]),
        "fixed": fixed if speed is not None else None,
        "sla_met_pct": round(within / fixed, 3) if fixed else None,
        "avg_days_fix_p1": ((speed or {}).get("P1") or {}).get("avg"),
    }


def run(today, findings, hosts, out):
    """One weekly run. `hosts` maps aid -> last-seen date."""
    snaps, hist_file = out / "data" / "snapshots", out / "data" / "history.csv"
    snaps.mkdir(parents=True, exist_ok=True)

    online = {aid for aid, seen in hosts.items() if (today - seen).days < policy.STALE_DAYS}
    prev_book = latest(out, "*Remediation Plan.xlsx", today)
    tracker = workbook.read_tracker(prev_book)
    accepted = {k for k, v in tracker.items() if str(v.get("Status") or "").startswith("Accepted")}
    policy.enrich(findings, today, accepted, online)

    prev_snap = latest(snaps, "*.json.gz", today)
    prev = json.load(gzip.open(prev_snap, "rt", encoding="utf-8")) if prev_snap else None
    speed = policy.fix_speed(prev["findings"], findings, set(hosts), today) if prev else None
    plan = policy.by_fix(findings)

    history = []
    if hist_file.exists():
        with hist_file.open(newline="") as fh:
            history = [r for r in csv.DictReader(fh) if r["date"] != today.isoformat()]
        for r in history:
            for k, v in r.items():
                r[k] = v if k == "date" else (float(v) if "." in v else int(v)) if v else None
    history.append(history_row(today, findings, speed))
    with hist_file.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(history[-1].keys()))
        w.writeheader()
        w.writerows(history)

    path = out / f"{today.isoformat()} Remediation Plan.xlsx"
    workbook.build(path, today, findings, plan, policy.waves(findings), speed or {},
                   prev and prev["fixes"], tracker, history, SOURCE)
    with gzip.open(snaps / f"{today.isoformat()}.json.gz", "wt", encoding="utf-8") as fh:
        json.dump({"findings": policy.snapshot(findings),
                   "fixes": {fix: g["n"] for fix, g in plan}}, fh)
    h = history[-1]
    print(f"{today}: {h['open']:,} findings | P1 {h['p1']} (overdue {h['overdue_p1']}) | "
          f"fixed since last run {h['fixed'] if h['fixed'] is not None else '-'} -> {path.name}")
    return path


def demo_edits(path, week):
    """Simulate the analyst filling in Owner / Status / Notes after the first run."""
    if week != 0:
        return
    from openpyxl import load_workbook
    edits = {
        "Update Google Chrome to 131.0.6778.86": ("IT", "In progress", "Forced update via browser policy"),
        "Update Microsoft Windows Server 2022 cumulative update (KB-DEMO-02)":
            ("IT", "In progress", "Saturday maintenance window"),
        "Update OpenSSL to 3.0.15": ("Vendor", "Accepted risk",
                                     "Bundled in vendor app; vendor fix due next quarter. Approved by IT manager. "
                                     "Review in 90 days"),
    }
    wb = load_workbook(path)
    ws = wb[workbook.PLAN]
    hdr = {ws.cell(1, c).value: c for c in range(1, ws.max_column + 1)}
    for r in range(2, ws.max_row + 1):
        e = edits.get(ws.cell(r, hdr[workbook.FIX_COL]).value)
        if e:
            for k, v in zip(("Owner", "Status", "Notes"), e):
                ws.cell(r, hdr[k], v)
    wb.save(path)


SOURCE = "CrowdStrike Falcon Exposure Management"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--demo", action="store_true", help="run 4 weeks against a fake environment")
    ap.add_argument("--date", help="run date (YYYY-MM-DD), default today")
    ap.add_argument("--out", help="output folder")
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.date) if args.date else dt.date.today()

    if args.demo:
        import demo_source
        SOURCE = "DEMO DATA (fake environment)"
        out = Path(args.out) if args.out else HERE / "demo-output"
        shutil.rmtree(out, ignore_errors=True)
        first = today - dt.timedelta(days=today.weekday(), weeks=3)  # Mondays
        for wk, (day, findings, hosts) in enumerate(demo_source.weeks(first, 4)):
            demo_edits(run(day, findings, hosts, out), wk)
    else:
        import falcon_source
        out = Path(args.out) if args.out else HERE / "output"
        findings, hosts = falcon_source.load(today)
        run(today, findings, hosts, out)
