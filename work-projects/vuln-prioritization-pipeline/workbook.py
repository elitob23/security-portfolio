"""Excel output: one workbook per weekly run.

Sheets: Summary (scorecard + this week's waves), Remediation Plan (one row per fix, with
Owner / Status / Notes that carry forward), Hosts, Ranked Findings, Trend, Method.
"""
import datetime as dt

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import policy

FONT = "Aptos Narrow"
NAVY = "1F3864"
TITLE = Font(name=FONT, size=16, bold=True, color=NAVY)
SUB = Font(name=FONT, size=10, italic=True, color="595959")
H2 = Font(name=FONT, size=12, bold=True, color=NAVY)
HDR_FONT = Font(name=FONT, size=10, bold=True, color="FFFFFF")
HDR_FILL = PatternFill("solid", fgColor=NAVY)
BODY = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
INPUT = Font(name=FONT, size=10, color="0000FF")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
BAD = PatternFill("solid", fgColor="F8CBAD")
GOOD = PatternFill("solid", fgColor="E2EFDA")
TIER_FILL = {t: PatternFill("solid", fgColor=c) for t, c in
             {"P1": "F8CBAD", "P2": "FCE4D6", "P3": "FFF2CC", "P4": "E2EFDA"}.items()}
WAVE_FILL = {n: PatternFill("solid", fgColor=c) for n, c in {1: "BDD7EE", 2: "F8CBAD", 3: "FCE4D6", 4: "FFF2CC"}.items()}
LINE = Border(bottom=Side(style="thin", color="D9D9D9"))
WRAP = Alignment(wrap_text=True, vertical="top")
STATUSES = ["Not started", "In progress", "Deployed - awaiting reboot", "Done", "Accepted risk"]
PLAN = "Remediation Plan"
FIX_COL = "Fix (patch / update)"


# ------------------------------------------------------------------ helpers
def _header(ws, row, names, widths=None, col=1):
    for j, n in enumerate(names, col):
        c = ws.cell(row, j, n)
        c.font, c.fill = HDR_FONT, HDR_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
        if widths:
            ws.column_dimensions[get_column_letter(j)].width = widths[j - col]


def _row(ws, row, vals, inputs=(), wrap=(), col=1):
    for j, v in enumerate(vals, col):
        c = ws.cell(row, j, v)
        c.font, c.border = BODY, LINE
        if isinstance(v, dt.date):
            c.number_format = "yyyy-mm-dd"
        if j in inputs:
            c.font, c.fill = INPUT, INPUT_FILL
        if j in wrap:
            c.alignment = WRAP


def _title(ws, text, sub):
    ws["A1"], ws["A2"] = text, sub
    ws["A1"].font, ws["A2"].font = TITLE, SUB
    ws.sheet_view.showGridLines = False


def _names(hosts, n=8):
    hosts = sorted(hosts)
    return ", ".join(hosts[:n]) + (f" (+{len(hosts) - n} more)" if len(hosts) > n else "")


# ------------------------------------------------------------------ carry-forward
def read_tracker(path):
    """Owner / Status / Notes per fix from last week's workbook, so edits aren't lost each week."""
    if not path:
        return {}
    ws = load_workbook(path, data_only=True)[PLAN]
    hdr = {ws.cell(1, c).value: c for c in range(1, ws.max_column + 1)}
    out = {}
    for r in range(2, ws.max_row + 1):
        fix = ws.cell(r, hdr[FIX_COL]).value
        vals = {k: ws.cell(r, hdr[k]).value for k in ("Owner", "Status", "Notes")}
        if fix and any(v not in (None, "", "Not started") for v in vals.values()):
            out[fix] = vals
    return out


# ------------------------------------------------------------------ build
def build(path, today, findings, plan, waves, speed, prev_fix_counts, tracker, history, source):
    wb = Workbook()
    wb.active.title = "Summary"
    _summary(wb.active,today, findings, waves, speed, tracker, source)
    _plan(wb.create_sheet(PLAN), today, plan, prev_fix_counts, tracker)
    _hosts(wb.create_sheet("Hosts"), findings)
    _ranked(wb.create_sheet("Ranked Findings"), findings)
    _trend(wb.create_sheet("Trend"), history)
    _method(wb.create_sheet("Method"), source)
    wb.save(path)


def _summary(ws, today, findings, waves, speed, tracker, source):
    _title(ws, f"Vulnerability Remediation Plan, week of {today:%Y-%m-%d}",
           f"Source: {source}. Tiers, SLA and scoring are on the Method sheet.")
    for col, w in zip("ABCDEFGHI", [10, 54, 7, 8, 10, 10, 11, 12, 60]):
        ws.column_dimensions[col].width = w

    # --- scorecard
    ws["A4"] = "Where we stand"
    ws["A4"].font = H2
    _header(ws, 5, ["Tier", "SLA", "Open","Overdue", "Due this week", "Fixed since last run",
                    "% fixed in SLA", "Avg days to fix"])
    r = 6
    for t in policy.TIERS:
        mine = [f for f in findings if f["tier"] == t]
        s = speed.get(t, {})
        pct = round(s["within"] / s["fixed"], 3) if s.get("fixed") else None
        _row(ws, r, [t, f"Fix within {policy.SLA[t]} days of first seen", len(mine), sum(f["overdue"] for f in mine),
                     sum(f["due_week"] for f in mine), s.get("fixed", 0), pct, s.get("avg")])
        ws.cell(r, 1).fill = TIER_FILL[t]
        ws.cell(r, 7).number_format = "0%"
        if t == "P1" and any(f["overdue"] for f in mine):
            ws.cell(r, 4).fill = BAD
        r += 1
    _row(ws, r, ["Total", None, len(findings), sum(f["overdue"] for f in findings),
                 sum(f["due_week"] for f in findings), sum(v.get("fixed", 0) for v in speed.values())])
    for j in range(1, 7):
        ws.cell(r, j).font = BOLD
    r += 1
    ext_p1 = sum(1 for f in findings if f["ext"] and f["tier"] == "P1")
    srv_p1 = len({f["host"] for f in findings if f["srv"] and f["tier"] == "P1"})
    ws.cell(r + 1, 1, f"Internet-facing P1 findings: {ext_p1}    Servers/DCs with a P1: {srv_p1}").font = BOLD

    # --- waves
    r += 3
    ws.cell(r, 1, "This week's plan").font = H2
    ws.cell(r + 1, 1, "Work top to bottom. Hosts offline for "
                      f"{policy.STALE_DAYS}+ days and fixes marked Accepted risk are left out.").font = SUB
    r += 2
    _header(ws, r, ["Wave", "Fix", "Tier", "Hosts", "Findings", "Overdue", "Top score", "", "Hosts affected"])
    r += 1
    for n, name, why, rows in waves:
        ws.cell(r, 1, f"Wave {n}").font = BOLD
        ws.cell(r, 2, f"{name}: {why}").font = BOLD
        for j in range(1, 10):
            ws.cell(r, j).fill = WAVE_FILL[n]
        r += 1
        if not rows:
            ws.cell(r, 2, "Nothing in this wave this week").font = SUB
            r += 1
        for fix, g in rows.items():
            _row(ws, r, [None, fix, g["tier"], len(g["hosts"]), g["n"], g["overdue"], g["score"], None,
                         _names(g["hosts"])])
            ws.cell(r, 3).fill = TIER_FILL[g["tier"]]
            if g["overdue"]:
                ws.cell(r, 6).fill = BAD
            r += 1

    # --- accepted risk
    acc = {k: v for k, v in tracker.items() if str(v.get("Status") or "").startswith("Accepted")}
    if acc:
        r += 1
        ws.cell(r, 1, "Accepted risk (not in the waves or overdue counts)").font = H2
        r += 1
        _header(ws, r, ["", "Fix", "", "", "", "", "", "", "Reason / approver / review date"])
        for fix, v in acc.items():
            r += 1
            _row(ws, r, [None, fix, None, None, None, None, None, None, v.get("Notes")])
    ws.freeze_panes = "A4"


def _plan(ws, today, plan, prev_counts, tracker):
    cols = ["#", FIX_COL, "Top Tier", "Top Score", "Findings", "P1", "P2", "P3", "P4", "Overdue",
            "Due This Week", "Hosts", "CVEs", "Servers / DCs", "Earliest Due", "Last Week", "Change",
            "Owner", "Status", "Notes"]
    _header(ws, 1, cols, [5, 54, 7, 8, 9, 6, 6, 6, 6, 9, 9, 7, 6, 28, 11, 9, 8, 14, 22, 40])
    ws.freeze_panes = "C2"
    for i, (fix, g) in enumerate(plan, 2):
        tv = tracker.get(fix, {})
        last = prev_counts.get(fix) if prev_counts is not None else None
        change = (g["n"] - last) if last is not None else ("new" if prev_counts is not None else None)
        _row(ws, i, [i - 1, fix, g["tier"], g["score"], g["n"], g["P1"], g["P2"], g["P3"], g["P4"], g["overdue"],
                     g["due_week"], len(g["hosts"]), len(g["cves"]), _names(g["servers"], 4), g["due"], last,
                     change, tv.get("Owner"), tv.get("Status") or "Not started", tv.get("Notes")],
             inputs=(18, 19, 20))
        ws.cell(i, 3).fill = TIER_FILL[g["tier"]]
        if g["due"] < today:
            ws.cell(i, 15).fill = BAD
        if isinstance(change, int) and change < 0:
            ws.cell(i, 17).fill = GOOD
    last_row = len(plan) + 1
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{last_row}"
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"S2:S{max(last_row, 2)}")
    ws.cell(last_row + 2, 2, "Yellow cells (Owner, Status, Notes) are yours. They carry forward to next "
                             "week's workbook. Red Earliest Due = already past SLA.").font = SUB


def _hosts(ws, findings):
    per = {}
    for f in findings:
        d = per.setdefault(f["host"], dict(f=f, n=0, overdue=0, score=0, fixes={}, **{t: 0 for t in policy.TIERS}))
        d["n"] += 1
        d[f["tier"]] += 1
        d["overdue"] += f["overdue"]
        d["score"] = max(d["score"], f["score"])
        if policy.ORDER[f["tier"]] < policy.ORDER[d["fixes"].get(f["fix"], "P4")]:
            d["fixes"][f["fix"]] = f["tier"]
        d["fixes"].setdefault(f["fix"], f["tier"])
    rows = sorted(per.values(), key=lambda d: (not d["f"]["ext"], not d["f"]["srv"], -d["P1"], -d["overdue"]))
    cols = ["Hostname", "Host Type", "Site", "Online", "Findings", "P1", "P2", "P3", "P4", "Overdue",
            "Top Score", "Fixes needed (highest tier first)"]
    _header(ws, 1, cols, [20, 16, 13, 8, 9, 5, 5, 5, 5, 8, 9, 90])
    ws.freeze_panes = "B2"
    for i, d in enumerate(rows, 2):
        f = d["f"]
        fixes = sorted(d["fixes"].items(), key=lambda kv: policy.ORDER[kv[1]])
        _row(ws, i, [f["host"], f["htype"], f["site"], "Yes" if f["online"] else "No", d["n"], d["P1"], d["P2"],
                     d["P3"], d["P4"], d["overdue"], d["score"], "; ".join(f"[{t}] {k}" for k, t in fixes)],
             wrap=(12,))
        if d["P1"]:
            ws.cell(i, 6).fill = BAD
        if not f["online"]:
            ws.cell(i, 4).fill = BAD
    ws.auto_filter.ref = f"A1:L{len(rows) + 1}"


def _ranked(ws, findings):
    cols = ["Rank", "Tier", "Score", "Due Date", "Overdue", "Hostname", "Host Type", "Site", "CVE", "Product",
            "CVSS Severity", "CVSS", "ExPRT", "Exploit Status", "CISA KEV", "Automatable", "Scanner Risk",
            "First Seen", "Days Open", "Fix"]
    _header(ws, 1, cols, [6, 6, 7, 11, 8, 18, 16, 12, 16, 22, 10, 6, 10, 8, 8, 10, 8, 11, 8, 54])
    ws.freeze_panes = "F2"
    listed = [f for f in findings if f["tier"] != "P4" or f["overdue"]]
    for i, f in enumerate(listed, 2):
        _row(ws, i, [i - 1, f["tier"], f["score"], f["due"], "Yes" if f["overdue"] else "No", f["host"], f["htype"],
                     f["site"], f["cve"], f["product"], f["sev"], f["cvss"], f["exprt"], f["exploit"],
                     "Yes" if f["kev"] else "No", "Yes" if f["auto"] else "No", f["frisk"], f["first"], f["days"],
                     f["fix"]])
        ws.cell(i, 2).fill = TIER_FILL[f["tier"]]
        if f["overdue"]:
            ws.cell(i, 5).fill = BAD
    ws.auto_filter.ref = f"A1:T{len(listed) + 1}"
    ws.cell(len(listed) + 3, 1, "Lists every P1-P3 finding and every overdue P4. On-time P4s are counted "
                                "everywhere else but not listed, to keep the file small.").font = SUB


def _trend(ws, history):
    cols = list(history[0].keys()) if history else []
    _header(ws, 1, cols, [12] * len(cols))
    for i, h in enumerate(history, 2):
        _row(ws, i, [h[c] for c in cols])
    if len(history) < 2:
        ws.cell(3, 1, "Trend charts appear once there are two or more weekly runs.").font = SUB
        return
    n = len(history) + 1
    for anchor, kind, title, names in [
            ("B" + str(n + 3), LineChart, "Open findings by tier", ["p1", "p2", "p3", "overdue"]),
            ("J" + str(n + 3), BarChart, "Findings fixed per run", ["fixed"])]:
        ch = kind()
        ch.title, ch.height, ch.width = title, 7.5, 15
        ch.x_axis.delete = ch.y_axis.delete = False  # newer Excel hides axes unless this is explicit
        ch.y_axis.majorGridlines = None
        for name in names:
            c = cols.index(name) + 1
            ch.add_data(Reference(ws, min_col=c, min_row=1, max_row=n), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n))
        ch.legend.position = "r"
        for sr in ch.series:
            sr.smooth = False
        ws.add_chart(ch, anchor)


def _method(ws, source):
    _title(ws, "Method", "How findings are scoped, tiered, scored and planned.")
    for col, w in zip("ABC", [40, 12, 90]):
        ws.column_dimensions[col].width = w
    ws["A4"] = "Score = scanner risk score (0-100) + these points. Ranks findings inside a tier."
    ws["A4"].font = BOLD
    _header(ws, 5, ["Factor", "Points", "Why"])
    r = 6
    for _k, label, pts, why in policy.WEIGHTS:
        _row(ws, r, [label, pts, why])
        r += 1
    r += 1
    ws.cell(r, 1, "Tier rules (first match wins)").font = BOLD
    _header(ws, r + 1, ["Tier", "SLA (days)", "Rule"])
    r += 2
    for t, rule in policy.TIER_RULES:
        _row(ws, r, [t, policy.SLA.get(t, "by tier"), rule], wrap=(3,))
        if t in TIER_FILL:
            ws.cell(r, 1).fill = TIER_FILL[t]
        r += 1
    r += 1
    ws.cell(r, 1, "Waves (this week's plan)").font = BOLD
    _header(ws, r + 1, ["Wave", "Cap", "What goes in it"])
    caps = {1: policy.EXT_CAP, 2: "none", 3: policy.WS_P1_CAP, 4: policy.OVERDUE_CAP}
    r += 2
    for n, name, why in policy.WAVES:
        _row(ws, r, [f"{n}. {name}", caps[n], why], wrap=(3,))
        ws.cell(r, 1).fill = WAVE_FILL[n]
        r += 1
    r += 1
    for note in [f"Source: {source}.",
                 "Scope: open, confirmed findings, minus those the scanner has evaluated as not exploitable.",
                 "SLA clock starts at first-seen. Due date = first seen + tier SLA. Overdue = past due on the run date.",
                 "Fixed = in last run's snapshot, gone now, and the host is still reporting (so an offline host "
                 "doesn't look like a fix).",
                 "Accepted risk (with reason, approver and review date in Notes) removes a fix from the waves "
                 "and the overdue counts."]:
        ws.cell(r, 1, note).font = BODY
        r += 1
