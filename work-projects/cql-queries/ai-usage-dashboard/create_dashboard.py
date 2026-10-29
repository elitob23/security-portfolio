"""Create the "AI Usage – Company" NG-SIEM dashboard from queries.md.

Reads each "## N. <Title> (<Chart>)" section in queries.md, takes the first CQL code
block under it, and builds a LogScale dashboard YAML template (30-day shared time range).
Shows what it will create, asks for confirmation, then uploads it with
NGSIEM.create_dashboard_from_template in your Falcon cloud region.

The YAML is always written next to this script (ai_usage_dashboard.yaml) so it can also
be imported by hand in the Falcon console.

Usage:
    python create_dashboard.py              # preview, confirm, create
    python create_dashboard.py --dry-run    # preview and write YAML only, no sign-in
    python create_dashboard.py --region eu-1 # override the cloud region
"""
import argparse
import json
import re
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ENV = HERE / ".env"
DASHBOARD_NAME = "AI Usage – Company"
DEFAULT_REGION = "us-1"
REGIONS = ["us-1", "us-2", "eu-1", "us-gov-1", "us-gov-2"]
TIME_RANGE = "30d"
SCHEMA = "https://schemas.humio.com/dashboard/v0.24.0"

CHART_TYPES = {
    "time chart": "time-chart",
    "bar": "bar-chart",
    "table": "table-view",
}
CHART_OPTIONS = {
    "time-chart": {"connect-points": False, "imputation": "none", "legend": True},
    "bar-chart": {"barChartOrientation": "horizontal", "legend": False},
    "table-view": {"row-numbers-enabled": False},
}


def load_env(path):
    """Parse a KEY=VALUE env file without extra dependencies."""
    env = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env


def parse_queries(path):
    """Return [{title, chart, query}] from the numbered sections of queries.md."""
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"^## (?=\d+\.)", text, flags=re.M)[1:]
    widgets = []
    for section in sections:
        heading = section.splitlines()[0]
        match = re.match(r"\d+\.\s*(.+?)\s*\(([^)]+)\)\s*$", heading)
        if not match:
            sys.exit(f"Can't read chart type from heading: {heading!r}")
        title, chart = match.group(1), match.group(2).strip().lower()
        if chart not in CHART_TYPES:
            sys.exit(f"Unknown chart type {chart!r} in heading: {heading!r}")
        code = re.search(r"```[^\n]*\n(.*?)```", section, flags=re.S)
        if not code:
            sys.exit(f"No query block under heading: {heading!r}")
        widgets.append({"title": title, "chart": CHART_TYPES[chart], "query": code.group(1).rstrip()})
    if not widgets:
        sys.exit(f"No '## N. Title (Chart)' sections found in {path}")
    return widgets


def layout(widgets):
    """Time charts span the full 12-column grid; everything else goes two per row."""
    y, col = 0, 0
    for w in widgets:
        if w["chart"] == "time-chart":
            if col:
                y, col = y + 5, 0
            w.update(x=0, y=y, width=12, height=5)
            y += 5
        else:
            w.update(x=col, y=y, width=6, height=6)
            col += 6
            if col == 12:
                y, col = y + 6, 0
    return widgets


def yaml_scalar(value):
    """JSON strings, numbers, and booleans are valid YAML flow scalars."""
    return json.dumps(value, ensure_ascii=False)


def build_yaml(widgets):
    lines = [
        f"$schema: {SCHEMA}",
        f"name: {yaml_scalar(DASHBOARD_NAME)}",
        "updateFrequency: never",
        "timeSelector: {}",
        "sharedTimeInterval:",
        "  enabled: true",
        "  isLive: false",
        f"  start: {TIME_RANGE}",
        "labels:",
        "- AI",
        "widgets:",
    ]
    for w in widgets:
        w["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"ai-usage-dashboard/{w['title']}"))
        lines += [
            f"  {w['id']}:",
            f"    x: {w['x']}",
            f"    y: {w['y']}",
            f"    height: {w['height']}",
            f"    width: {w['width']}",
            "    queryString: |-",
            *[f"      {q}" if q else "" for q in w["query"].splitlines()],
            "    end: now",
            f"    start: {TIME_RANGE}",
            "    options:",
            *[f"      {k}: {yaml_scalar(v)}" for k, v in CHART_OPTIONS[w["chart"]].items()],
            f"    visualization: {w['chart']}",
            f"    title: {yaml_scalar(w['title'])}",
            "    isLive: false",
            "    type: query",
        ]
    return "\n".join(lines) + "\n"


def preview(widgets, yaml_path, search_domain, region):
    print(f"\nDashboard:     {DASHBOARD_NAME}")
    print(f"Region:        {region}")
    print(f"Search domain: {search_domain}")
    print(f"Time range:    last {TIME_RANGE} (shared across all widgets)")
    print(f"YAML template: {yaml_path}\n")
    print(f"{'#':<3}{'Widget':<55}{'Chart':<13}{'Grid (x,y w×h)'}")
    for i, w in enumerate(widgets, 1):
        grid = f"{w['x']},{w['y']} {w['width']}×{w['height']}"
        print(f"{i:<3}{w['title'][:54]:<55}{w['chart']:<13}{grid}")
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--queries", type=Path, default=HERE / "queries.md")
    parser.add_argument("--env", type=Path, default=DEFAULT_ENV, help="Env file with FALCON_CLIENT_ID/SECRET")
    parser.add_argument("--region", choices=REGIONS,
                        help=f"Falcon cloud region (default: FALCON_REGION from the env file, else {DEFAULT_REGION})")
    parser.add_argument("--search-domain", default="all", choices=["all", "falcon", "third-party"])
    parser.add_argument("--dry-run", action="store_true", help="Preview and write YAML only; don't sign in")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    widgets = layout(parse_queries(args.queries))
    template = build_yaml(widgets)
    yaml_path = HERE / "ai_usage_dashboard.yaml"
    yaml_path.write_text(template, encoding="utf-8")
    env = load_env(args.env) if args.env.exists() else {}
    region = args.region or env.get("FALCON_REGION") or DEFAULT_REGION
    preview(widgets, yaml_path, args.search_domain, region)

    if args.dry_run:
        print("Dry run: nothing created.")
        return

    from falconpy import NGSIEM

    if not env.get("FALCON_CLIENT_ID") or not env.get("FALCON_CLIENT_SECRET"):
        sys.exit(f"FALCON_CLIENT_ID and FALCON_CLIENT_SECRET must be set in {args.env} (see README.md).")
    ngsiem = NGSIEM(client_id=env["FALCON_CLIENT_ID"],
                    client_secret=env["FALCON_CLIENT_SECRET"],
                    base_url=region)

    existing = ngsiem.list_dashboards(search_domain=args.search_domain,
                                      filter=f"name:~'{DASHBOARD_NAME}'", limit="50")
    if existing["status_code"] != 200:
        sys.exit(f"Sign-in or dashboard listing failed ({existing['status_code']}): "
                 f"{existing['body'].get('errors')}")
    if existing["body"].get("resources"):
        print(f"Warning: a dashboard matching '{DASHBOARD_NAME}' already exists "
              f"({len(existing['body']['resources'])} match). Creating will add another.\n")

    if input(f"Create '{DASHBOARD_NAME}' with {len(widgets)} widgets? Type 'yes' to continue: ").strip().lower() != "yes":
        print("Cancelled: nothing created.")
        return

    result = ngsiem.create_dashboard_from_template(search_domain=args.search_domain,
                                                   name=DASHBOARD_NAME,
                                                   yaml_template=template.encode("utf-8"))
    body = result["body"]
    if result["status_code"] not in (200, 201):
        sys.exit(f"Create failed ({result['status_code']}): {body.get('errors')}\n"
                 f"Import {yaml_path} in the console instead (see README.md).")
    # resources may hold the new ID as a plain string or as a {"id", "name"} object
    created = (body.get("resources") or ["n/a"])[0]
    if isinstance(created, dict):
        created = created.get("id", "n/a")
    print(f"Created '{DASHBOARD_NAME}' (id: {created}).")
    print("Open it in Falcon: Next-Gen SIEM > Log management > Dashboards.")


if __name__ == "__main__":
    main()
