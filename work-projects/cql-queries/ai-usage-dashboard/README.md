# ai-usage-dashboard

A six-widget Falcon Next-Gen SIEM dashboard that shows how generative AI services and local models are being used across the company over the last 30 days, built from CQL queries and created through the NG-SIEM API.

**Author:** Elias Tobin

[← Back to CQL Library](../README.md) · [← Back to portfolio home](../../../README.md)

Query file: [`queries.md`](queries.md)
Build script: [`create_dashboard.py`](create_dashboard.py)
Dashboard template: [`ai_usage_dashboard.yaml`](ai_usage_dashboard.yaml)

## Purpose

The [`ai-usage`](../ai-usage) query answers *who is using AI right now* as a one-off search. This dashboard turns that into something that can be checked at a glance, without anyone writing CQL, using only data the Falcon sensor already collects.

Typical uses:

- Tracking AI adoption across the fleet over time
- Seeing which AI services are most widely used, and by which departments
- Finding heavy users and hosts running AI desktop apps or local models
- Catching AI services that show up for the first time

Keeping the dashboard as queries plus a build script means it lives in version control. Changes are reviewable, and the dashboard can be rebuilt in any tenant.

## Services covered

| ai_service label    | Domains matched                          |
|---------------------|------------------------------------------|
| OpenAI / ChatGPT    | `chatgpt.com`, `openai.com`              |
| Anthropic / Claude  | `claude.ai`, `anthropic.com`             |
| Google Gemini       | `gemini.google.com`                      |
| Microsoft Copilot   | `copilot.microsoft.com`                  |
| Perplexity          | `perplexity.ai`                          |
| DeepSeek            | `deepseek.com`                           |
| Hugging Face        | `huggingface.co`                         |
| Character.AI        | `character.ai`                           |
| Mistral             | `mistral.ai`                             |

Matching is case-insensitive and anchored (`(^|\.)domain$`), so each pattern matches the domain and its subdomains only.

## How it works

`queries.md` holds one section per widget, headed `## N. Title (Chart type)` and followed by a CQL code block. The queries use `DnsRequest` and `ProcessRollup2` events with no platform filter, plus the built-in `aid_master_main.csv` lookup for hostnames and OUs. `DnsRequest` has no user field, so the user-based widgets join each DNS request to the `ProcessRollup2` of the process that made it.

`create_dashboard.py` parses each section, lays the widgets out on the 12-column dashboard grid, and writes a LogScale dashboard template to `ai_usage_dashboard.yaml` with a shared 30-day time range. It then shows a preview, warns if a dashboard with the same name already exists, and asks you to type `yes` before creating it with `NGSIEM.create_dashboard_from_template`. It always creates a new dashboard and never updates or deletes an existing one.

## Output

| # | Widget                                              | Chart      | Description                                                              |
|---|-----------------------------------------------------|------------|--------------------------------------------------------------------------|
| 1 | Unique users and hosts using AI per day             | Time chart | Daily count of distinct users and hosts reaching an AI service           |
| 2 | Top AI services by unique hosts                     | Bar        | Each service's distinct host count and total DNS requests                |
| 3 | Top 20 users by AI requests                         | Table      | Heaviest users, how many hosts they use, and the domains they reached    |
| 4 | AI usage by host group / department                 | Bar        | Distinct hosts and requests per Active Directory OU                      |
| 5 | Hosts running local models or AI desktop apps       | Table      | ChatGPT, Claude, Copilot, Ollama, LM Studio, GPT4All and llama.cpp launches per host, with first and last seen |
| 6 | New AI services seen for the first time this week   | Table      | Services first seen in the last 7 days, with hosts and domains           |

## Usage

**Create through the API**

1. Install the dependency: `py -m pip install crowdstrike-falconpy`
2. Copy `.env.example` to `.env` in this folder and fill in `FALCON_CLIENT_ID`, `FALCON_CLIENT_SECRET` and `FALCON_REGION`. The API client needs the NG-SIEM **write** scope. `.env` is excluded by the repo's `.gitignore`, and no credentials are hardcoded.
3. Run `py create_dashboard.py --dry-run` to preview the widgets and write the YAML without signing in.
4. Run `py create_dashboard.py` and type `yes` to create the dashboard.

Options: `--env` to use a different env file, `--region` to override the region, and `--search-domain` (`all`, `falcon` or `third-party`).

**Import manually**

1. Open **Next-Gen SIEM → Log management → Dashboards** in Falcon.
2. Open the create menu and choose **Import dashboard**.
3. Upload `ai_usage_dashboard.yaml` or paste in its contents.
4. Open the dashboard. The shared time selector should default to **Last 30 days**.

If a widget shows an error or no data, open it in Advanced event search with **Edit query**, fix it there, copy the fix back into `queries.md`, and rerun the script.

To add a service, add its domain to the AI domain filter regex and a branch to the `case` block in `queries.md`, then rerun the script.

## Limitations and tuning

- **The queries haven't been tested against live data.** Run each one in Advanced event search before you rely on the dashboard.
- **A DNS lookup doesn't prove someone used the service.** Link previews, browser prefetching and documentation pages all trigger lookups. Cached lookups and DNS-over-HTTPS aren't logged, so counts are a lower bound.
- **User attribution depends on a process join.** If a long-running browser process started before the 30-day window, its DNS requests get no user. Machine and system accounts (names ending in `$`, `SYSTEM`, and so on) are filtered out.
- **The joins are expensive.** Widgets 1 and 3 join `DnsRequest` to `ProcessRollup2` over 30 days. Widget 1 has a simpler, hosts-only fallback query in `queries.md` for large environments.
- **"Department" means AD OU.** To group by Falcon host group instead, swap `OU` for the host-group field in your tenant's `aid_master_main.csv`.
- **"New this week" only looks back 30 days.** A service last used more than 30 days ago shows up as new. Widen the time range on that widget if you need more history.
- **`anthropic.com` and `openai.com` include non-product traffic.** Marketing and docs pages count as usage. Narrow the patterns to the product and API domains to count only product use.

## Related

- [`ai-usage`](../ai-usage): the one-off query this dashboard grew out of

## Status

Draft
