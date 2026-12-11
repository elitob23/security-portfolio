# aruba-instant-on-parser

<img width="900" alt="Aruba Instant On Parser banner showing switch syslog parsed by a header regex, routed by category and mapped to ECS fields" src="banner.svg" />

A Falcon Next-Gen SIEM (LogScale) parser for syslog from HPE Aruba Instant On switches (1930 / 1960 series). It splits each line into ECS-style fields, so switch admin logins, config changes and port events can be searched and alerted on like any other data source.

**Author:** Elias Tobin

[← Back to CQL Library](../README.md) · [← Back to portfolio home](../../../README.md)

Parser file: [`aruba-instanton-syslog.yaml`](aruba-instanton-syslog.yaml)

| | |
|---|---|
| **Vendor** | HPE Aruba Instant On (1930 / 1960 switches) |
| **Data source** | Switch syslog (RFC 5424 header) |
| **Schema** | ECS 8.11, NG-SIEM parser standard |
| **Version** | 0.3.0 |
| **Status** | Production |

## Purpose

Instant On switches can send syslog, but Falcon NG-SIEM has no built-in parser for them. Without one, every event lands as a raw string, and you can't easily answer questions like *who logged in to the switch, from where, and did it work?*

This parser was built to:

- Make admin logins to the switch web UI searchable by user, source IP and result
- Flag config changes, such as a syslog server being removed, which could be an attempt to stop logging
- Sort port-level noise (link up/down, PoE, STP, LLDP) into its own category so it can be filtered out

## Log format

Every line follows the same header:

```text
<pri>1 <switch time> <switch ip> <CATEGORY> - <ACTION> - Hostname: <NAME>,<message>
```

Example:

```text
<190>1 2026-12-10T18:01:41Z 192.0.2.10 AAA - CONNECT - Hostname: <SW-01>,New https connection for user admin, source 192.0.2.50 destination 192.0.2.10 ACCEPTED
```

## How it works

1. **Header.** One regex splits every line into priority, switch time, switch IP, category, action, hostname and message. Severity is worked out from the priority (`priority % 8`).
2. **Standard labels.** Every event gets the NG-SIEM parser labels: `Vendor`, `event.module`, `event.dataset`, `event.kind`, `observer.type`, `ecs.version`, `Cps.version` and `Parser.version`.
3. **Per-category details.** A `case` block handles each category:

| Category | Extracted fields | ECS category / type |
|---|---|---|
| `AAA` (web UI logins) | `network.protocol`, `user.name`, `source.ip`, `destination.ip`, `event.outcome` (`ACCEPTED` → success, `REJECTED` → failure) | `authentication` / `start` or `end` |
| `SYSLOG`, `COPY` (config changes) | `Vendor.syslog_server` | `configuration` / `change` |
| Everything else (LINK, PoE, STP, LLDP) | `Vendor.port` | `network` / `info` |

**Timestamps.** `@timestamp` is the time the event arrived, not the switch's own time. The switch clocks aren't reliable, so switch time is kept as `Vendor.switch_time` only.

## Output

| Field | Description |
|---|---|
| `observer.hostname` | Switch name |
| `observer.ip[0]` | Switch IP |
| `event.action` | Action from the header (`CONNECT`, `REJECT`, `DISCONNECT`, `Down`, ...) |
| `Vendor.category` | Category from the header (`AAA`, `SYSLOG`, `LINK`, `NT_poe`, ...) |
| `Vendor.message` | The message text after the hostname |
| `Vendor.switch_time` | Timestamp the switch put on the event |
| `log.syslog.severity.code` | Syslog severity (0–7) |
| `user.name`, `source.ip`, `destination.ip` | Login details (AAA only) |
| `event.outcome` | `success` or `failure` (AAA only) |
| `Vendor.port` | Port the event refers to (port events only) |

## Usage

1. In Falcon, go to **Next-Gen SIEM → Log management → Parsers** and create a parser by importing `aruba-instanton-syslog.yaml`.
2. Run the built-in test cases to confirm every sample parses.
3. Point the switches' syslog at a Falcon LogScale Collector (or HEC data connector) that uses this parser.

Example search for failed logins to any switch:

```text
event.module="aruba-instant-on" event.category[0]="authentication" event.outcome="failure"
| groupBy([observer.hostname, user.name, source.ip], function=count())
```

## Limitations and tuning

- **Tested against 1930 / 1960 output only.** Other Instant On models, or other firmware versions, may format messages differently.
- **Unknown categories fall through to `network` / `info`.** To handle a new category that matters for security, add its own branch to the `case` block.
- **No outcome for `TERMINATED`.** Logouts are tagged `event.type=end` with no `event.outcome`, which is expected for ECS.
- **Test cases check parsing, not output.** They confirm each sample parses but don't yet assert expected field values.

## Related

- [LogScale community content](https://github.com/CrowdStrike/logscale-community-content): CrowdStrike's public parser library. This parser is planned as a contribution.

## Status

Production
