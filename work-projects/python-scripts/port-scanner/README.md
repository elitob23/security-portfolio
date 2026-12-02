# port-scanner

A small multithreaded TCP port scanner. Give it a host and a port range, and it lists the open ports with their common service names. It uses the Python standard library only.

**Author:** Elias Tobin

[← Back to python-scripts](../README.md) · [← Back to portfolio home](../../../README.md)

Script: [`portscanner.py`](portscanner.py) · Walkthrough: [`howitworks.txt`](howitworks.txt)

## Purpose

A learning project to understand what tools like Nmap are doing underneath: a TCP connect scan is just "try to open a connection on each port and see which ones answer." Writing it by hand makes it much easier to read real scanner output and firewall logs.

> Only scan hosts you own or are authorized to test.

## How It Works

1. Resolves the target hostname to an IP address.
2. Tries a TCP connection to every port in the range with a 0.5-second timeout (`connect_ex`). A result of `0` means something accepted the connection, so the port is open.
3. Checks 100 ports at a time with a thread pool, so a 1–1024 scan finishes in seconds.
4. Looks up the common service name for each open port (`getservbyport`) and prints the list.

For a line-by-line explanation, see [`howitworks.txt`](howitworks.txt).

## Usage

```bash
# Ports 1-1024 (default)
python portscanner.py 127.0.0.1

# A single port
python portscanner.py 127.0.0.1 443

# A custom range
python portscanner.py scanme.example 20 1024
```

Example output:

```text
Scanning 127.0.0.1 (127.0.0.1) ports 1-1024...
Port 135 is open (epmap)
Port 445 is open (microsoft-ds)
Scan complete
```

## Limitations

- **TCP connect scan only.** Every probe completes a full handshake, so it's noisy and easy to log. There's no SYN, UDP or version scanning.
- **Closed and filtered look the same.** A refused connection and a dropped one both count as "not open".
- **Service names are guesses** from the standard port list, not from talking to the service.

## Requirements

Python 3.10+ with the standard library only. [`requirements.txt`](requirements.txt) is kept for consistency and installs nothing.
