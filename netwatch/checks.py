"""Network checks. Each returns (ok, latency_ms, detail)."""
import platform
import re
import socket
import subprocess
import time


def parse_ping(output):
    """Return latency in ms from ping output, or None if there was no echo reply."""
    for line in output.splitlines():
        if "ttl=" in line.lower():  # only real replies carry a TTL
            match = re.search(r"[=<]\s*([\d.]+)\s*ms", line)
            if match:
                return float(match.group(1))
    return None


def ping(host, timeout=2):
    if platform.system() == "Windows":
        cmd = ["ping", "-4", "-n", "1", "-w", str(int(timeout * 1000)), host]
    elif platform.system() == "Darwin":
        cmd = ["ping", "-c", "1", "-W", str(int(timeout * 1000)), host]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, int(timeout))), host]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                             timeout=timeout + 5).stdout
    except FileNotFoundError:
        return False, None, "ping command not found"
    except subprocess.TimeoutExpired:
        return False, None, "timed out"
    latency = parse_ping(out)
    return (True, latency, "reply") if latency is not None else (False, None, "no reply")


def tcp(host, port, timeout=2):
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout):
            return True, (time.perf_counter() - start) * 1000, "connected"
    except ConnectionRefusedError:
        return False, None, "refused"
    except socket.timeout:
        return False, None, "timed out"
    except socket.gaierror:
        return False, None, "DNS lookup failed"
    except OSError as exc:
        return False, None, str(exc)


def dns(host, timeout=2):
    """Time a lookup with the system resolver (may be cached; timeout not applied)."""
    start = time.perf_counter()
    try:
        address = socket.getaddrinfo(host, None)[0][4][0]
    except (OSError, UnicodeError):
        return False, None, "DNS lookup failed"
    return True, (time.perf_counter() - start) * 1000, address


def run(target):
    kind = target["type"]
    if kind == "tcp":
        return tcp(target["host"], int(target["port"]))
    return {"ping": ping, "dns": dns}[kind](target["host"])
