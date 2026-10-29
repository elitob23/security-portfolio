# NG-SIEM Dashboard — AI Usage (last 30 days)

> **Status: UNTESTED.** These queries have not been validated against live data. Run each
> one in NG-SIEM Advanced Event Search in your own tenant before you rely on the dashboard.

Dashboard time range: **Last 30 days**. All queries use Falcon endpoint telemetry
(`DnsRequest`, `ProcessRollup2`) plus the built-in `aid_master_main.csv` lookup.

## Shared pieces

**AI domain filter** (put it on `DnsRequest`; it matches the domain and any subdomain):

```
DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i
```

**Service normalization** (used in several widgets):

```
| case {
    DomainName=/(^|\.)(chatgpt\.com|openai\.com)$/i     | ai_service := "OpenAI / ChatGPT";
    DomainName=/(^|\.)(claude\.ai|anthropic\.com)$/i    | ai_service := "Anthropic / Claude";
    DomainName=/(^|\.)gemini\.google\.com$/i            | ai_service := "Google Gemini";
    DomainName=/(^|\.)copilot\.microsoft\.com$/i        | ai_service := "Microsoft Copilot";
    DomainName=/(^|\.)perplexity\.ai$/i                 | ai_service := "Perplexity";
    DomainName=/(^|\.)deepseek\.com$/i                  | ai_service := "DeepSeek";
    DomainName=/(^|\.)huggingface\.co$/i                | ai_service := "Hugging Face";
    DomainName=/(^|\.)character\.ai$/i                  | ai_service := "Character.AI";
    DomainName=/(^|\.)mistral\.ai$/i                    | ai_service := "Mistral";
    * ;
  }
```

**User attribution:** `DnsRequest` has no `UserName` field. To get one, these queries join each
DNS event to the `ProcessRollup2` of the process that made the request
(`aid` + `ContextProcessId` = `aid` + `TargetProcessId`). Limitations:
- If a long-running browser process started before the 30-day window, its DNS requests get no user.
- Machine and system accounts (names ending in `$`, SYSTEM, etc.) are filtered out.

---

## 1. Unique users and hosts using AI per day (Time chart)

```
(#event_simpleName=ProcessRollup2) OR (#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i)
| case {
    #event_simpleName=ProcessRollup2 | falconPID := TargetProcessId;
    #event_simpleName=DnsRequest     | falconPID := ContextProcessId
                                     | dns_day := formatTime("%Y-%m-%d", field=@timestamp, timezone="UTC");
  }
| selfJoinFilter(field=[aid, falconPID], where=[{#event_simpleName=ProcessRollup2}, {#event_simpleName=DnsRequest}])
| groupBy([aid, falconPID], function=collect([UserName, dns_day]), limit=max)
| dns_day=*
| splitString(field=dns_day, by="\n", as=day)
| split(day)
| UserName!=/(\$$|^SYSTEM$|^LOCAL SERVICE$|^NETWORK SERVICE$)/i
| groupBy([day], function=[count(aid, distinct=true, as=unique_hosts), count(UserName, distinct=true, as=unique_users)])
| parseTimestamp(format="yyyy-MM-dd", field=day, timezone="UTC")
| timeChart(span=1d, function=[max(unique_hosts, as="Unique hosts"), max(unique_users, as="Unique users")])
```

*Simpler fallback if the join is too heavy (hosts only, straight from DNS):*

```
#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i
| timeChart(span=1d, function=count(aid, distinct=true, as="Unique hosts"))
```

---

## 2. Top AI services by unique hosts (Bar)

```
#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i
| case {
    DomainName=/(^|\.)(chatgpt\.com|openai\.com)$/i     | ai_service := "OpenAI / ChatGPT";
    DomainName=/(^|\.)(claude\.ai|anthropic\.com)$/i    | ai_service := "Anthropic / Claude";
    DomainName=/(^|\.)gemini\.google\.com$/i            | ai_service := "Google Gemini";
    DomainName=/(^|\.)copilot\.microsoft\.com$/i        | ai_service := "Microsoft Copilot";
    DomainName=/(^|\.)perplexity\.ai$/i                 | ai_service := "Perplexity";
    DomainName=/(^|\.)deepseek\.com$/i                  | ai_service := "DeepSeek";
    DomainName=/(^|\.)huggingface\.co$/i                | ai_service := "Hugging Face";
    DomainName=/(^|\.)character\.ai$/i                  | ai_service := "Character.AI";
    DomainName=/(^|\.)mistral\.ai$/i                    | ai_service := "Mistral";
    * ;
  }
| groupBy([ai_service], function=[count(aid, distinct=true, as=unique_hosts), count(as=dns_requests)])
| sort(unique_hosts, order=desc)
```

---

## 3. Top 20 users by AI requests (Table)

```
(#event_simpleName=ProcessRollup2) OR (#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i)
| case {
    #event_simpleName=ProcessRollup2 | falconPID := TargetProcessId;
    #event_simpleName=DnsRequest     | falconPID := ContextProcessId;
  }
| selfJoinFilter(field=[aid, falconPID], where=[{#event_simpleName=ProcessRollup2}, {#event_simpleName=DnsRequest}])
| groupBy([aid, falconPID], function=[collect([UserName, DomainName]), count(DomainName, as=ai_requests)], limit=max)
| ai_requests > 0
| UserName=*
| UserName!=/(\$$|^SYSTEM$|^LOCAL SERVICE$|^NETWORK SERVICE$)/i
| groupBy([UserName], function=[sum(ai_requests, as=ai_requests), count(aid, distinct=true, as=hosts), collect([DomainName], limit=20)])
| sort(ai_requests, order=desc, limit=20)
| rename(field=DomainName, as=domains_seen)
```

---

## 4. AI usage by host group / department (Bar)

Groups by Active Directory OU from `aid_master_main.csv` as a stand-in for department.
If you'd rather group by Falcon host group, replace `OU` with the host-group field in your
tenant's aid_master lookup (check what fields it has with
`readFile("aid_master_main.csv") | head(1)`).

```
#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i
| match(file="aid_master_main.csv", field=aid, include=[ComputerName, OU, SiteName], strict=false)
| default(field=OU, value="(no OU)")
| groupBy([OU], function=[count(aid, distinct=true, as=unique_hosts), count(as=ai_requests)])
| sort(unique_hosts, order=desc, limit=25)
```

---

## 5. Hosts running local models or AI desktop apps (Table)

Matches by image path: ChatGPT, Claude (desktop app and Claude Code CLI), Copilot, Ollama,
LM Studio (`LM Studio`, `lms`), GPT4All, and llama.cpp servers. Windows and macOS.

```
#event_simpleName=ProcessRollup2
| ImageFileName=/((\\|\/)(chatgpt|claude|copilot|ollama|ollama app|ollama_llama_server|lm studio|lms|llama-server|gpt4all)(\.exe)?$)|gpt4all|lm-studio|lmstudio/i
| case {
    ImageFileName=/ollama/i                                      | app := "Ollama"    | category := "Local model";
    ImageFileName=/(lm studio|lm-studio|lmstudio|\blms(\.exe)?$)/i | app := "LM Studio" | category := "Local model";
    ImageFileName=/gpt4all/i                                     | app := "GPT4All"   | category := "Local model";
    ImageFileName=/llama-server/i                                | app := "llama.cpp" | category := "Local model";
    ImageFileName=/chatgpt/i                                     | app := "ChatGPT"   | category := "Desktop app";
    ImageFileName=/claude/i                                      | app := "Claude"    | category := "Desktop app";
    ImageFileName=/copilot/i                                     | app := "Copilot"   | category := "Desktop app";
    *                                                            | app := FileName    | category := "Other";
  }
| match(file="aid_master_main.csv", field=aid, include=[ComputerName], strict=false)
| groupBy([aid, ComputerName], function=[collect([category, app, UserName]), count(as=launches), min(@timestamp, as=first_seen), max(@timestamp, as=last_seen)])
| first_seen := formatTime("%Y-%m-%d %H:%M", field=first_seen, timezone="UTC")
| last_seen  := formatTime("%Y-%m-%d %H:%M", field=last_seen,  timezone="UTC")
| sort(launches, order=desc, limit=200)
```

---

## 6. New AI services seen for the first time this week (Table)

"New" means first seen in the last 7 days **within the 30-day window**. Anything that was
also used 8 to 30 days ago is excluded. A service last used more than 30 days ago will
show up as new, so you can widen the time range on this widget if you need more history.

```
#event_simpleName=DnsRequest DomainName=/(^|\.)(chatgpt\.com|openai\.com|claude\.ai|anthropic\.com|gemini\.google\.com|copilot\.microsoft\.com|perplexity\.ai|deepseek\.com|huggingface\.co|character\.ai|mistral\.ai)$/i
| case {
    DomainName=/(^|\.)(chatgpt\.com|openai\.com)$/i     | ai_service := "OpenAI / ChatGPT";
    DomainName=/(^|\.)(claude\.ai|anthropic\.com)$/i    | ai_service := "Anthropic / Claude";
    DomainName=/(^|\.)gemini\.google\.com$/i            | ai_service := "Google Gemini";
    DomainName=/(^|\.)copilot\.microsoft\.com$/i        | ai_service := "Microsoft Copilot";
    DomainName=/(^|\.)perplexity\.ai$/i                 | ai_service := "Perplexity";
    DomainName=/(^|\.)deepseek\.com$/i                  | ai_service := "DeepSeek";
    DomainName=/(^|\.)huggingface\.co$/i                | ai_service := "Hugging Face";
    DomainName=/(^|\.)character\.ai$/i                  | ai_service := "Character.AI";
    DomainName=/(^|\.)mistral\.ai$/i                    | ai_service := "Mistral";
    * ;
  }
| match(file="aid_master_main.csv", field=aid, include=[ComputerName], strict=false)
| groupBy([ai_service], function=[min(@timestamp, as=first_seen), count(aid, distinct=true, as=unique_hosts), collect([ComputerName, DomainName], limit=25)])
| test(first_seen > (now() - 604800000))
| first_seen := formatTime("%Y-%m-%d %H:%M", field=first_seen, timezone="UTC")
| sort(first_seen, order=desc)
```

To catch new subdomains or endpoints instead (for example, a first-ever `api.deepseek.com`),
change `groupBy([ai_service], ...)` to `groupBy([ai_service, DomainName], ...)` and remove
`DomainName` from `collect`.
