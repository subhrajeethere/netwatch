# netwatch

A small network monitor in Python (3.9+, standard library only).

## Features
- Ping, TCP port and DNS checks, run in parallel
- UP / WARNING / DOWN status (DOWN after 3 failures in a row)
- Average latency, jitter and packet or check loss over the last 500 checks
- SQLite history, CSV export, live local dashboard

## Run
1. Find your router address: `ipconfig` (Windows, "Default Gateway") or `ip route` (Linux).
2. Put it in `targets.json`.
3. Start: `python -m netwatch`, then open http://127.0.0.1:8000

    python -m netwatch --once
    python -m netwatch --export report.csv
    python -m unittest discover -v

Only monitor devices and networks you own or have permission to check.

## How it works
`checks.py` tests targets, `store.py` saves and summarises, `web.py` serves the dashboard,
`__main__.py` runs the loop.

- **Ping** uses ICMP through the system command. A firewall may block it even when a host is up.
- **TCP** checks that a connection to a port succeeds.
- **DNS** times the system resolver, which may answer from cache.
- **Jitter** here is the average change between successive latencies.

## Troubleshooting with it
| Symptom | Likely area to check |
|---|---|
| Router down, everything down | Wi-Fi, cable, adapter or router |
| Router up, 8.8.8.8 down | Internet link or provider |
| 8.8.8.8 up, DNS down | DNS settings |
| DNS up, TCP down | The service or a firewall |

## Limitations
No alerts by email or SMS, no SNMP, IPv4 ping on Windows. The dashboard is local only.
