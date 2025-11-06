# backend/utils/network_scan.py
"""
Nmap-based agent discovery helper for NetGuardian backend.

Usage (from project root):
  > python -c "from backend.utils.network_scan import discover_agents; print(discover_agents())"
"""

import os
import socket
import time
import json
from typing import List, Dict, Optional

import nmap
import requests

# Config
AGENT_PORT = int(os.environ.get("AGENT_PORT", 5600))
PING_PATH = os.environ.get("AGENT_PING_PATH", "/ping")
HTTP_TIMEOUT = float(os.environ.get("AGENT_HTTP_TIMEOUT", 2.0))
NM_SCAN_TIMEOUT = os.environ.get("NM_SCAN_TIMEOUT", "10s")  # optional nmap arg if needed


def _get_local_ip() -> str:
    """
    Return primary outward-facing IPv4 address.
    Uses a UDP socket trick (no packet sent).
    Falls back to hostname resolution or 127.0.0.1.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Connect to public DNS — no packets sent
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def _subnet_from_ip(ip: str) -> str:
    """
    Convert x.y.z.w -> x.y.z.0/24 for local /24 scanning.
    If ip is localhost, return 127.0.0.1/32
    """
    if ip.startswith("127.") or ip == "0.0.0.0":
        return f"{ip}/32"
    parts = ip.split(".")
    if len(parts) == 4:
        return ".".join(parts[:3]) + ".0/24"
    return ip + "/24"


def discover_agents(subnet_override: Optional[str] = None) -> List[Dict]:
    """
    Run nmap against the local subnet to find hosts with AGENT_PORT open,
    then validate via an HTTP GET to /ping to confirm device_id and consent.

    Returns: list of dicts:
      [
        {
          "ip": "192.168.1.10",
          "port": 5600,
          "device_id": "agent-12345",
          "last_seen": "2025-11-03 20:12:01"
        },
        ...
      ]
    """
    local_ip = _get_local_ip()
    subnet = subnet_override or _subnet_from_ip(local_ip)

    print(f"[network_scan] scanning subnet {subnet} for port {AGENT_PORT} ...")
    nm = nmap.PortScanner()
    try:
        # run a TCP scan for the agent port; -T4 is moderately aggressive
        nm.scan(hosts=subnet, arguments=f"-p {AGENT_PORT} --open -T4")
    except Exception as e:
        print(f"[network_scan] nmap scan failed: {e}")
        return []

    discovered: List[Dict] = []
    for host in nm.all_hosts():
        # only consider hosts that reported the port as open
        try:
            tcp = nm[host].get("tcp", {})
            portinfo = tcp.get(AGENT_PORT)
            if not portinfo or portinfo.get("state") != "open":
                continue
        except Exception:
            continue

        # quick HTTP validation (ping) to confirm device identity and consent
        try:
            url = f"http://{host}:{AGENT_PORT}{PING_PATH}"
            r = requests.get(url, timeout=HTTP_TIMEOUT)
            if not r.ok:
                continue
            j = r.json()
            # only include consenting agents (default True if not present)
            if not j.get("consent", True):
                print(f"[network_scan] host {host} responded to ping but consent=False — skipping")
                continue

            device_id = j.get("device_id") or j.get("id") or host
            discovered.append({
                "ip": host,
                "port": AGENT_PORT,
                "device_id": device_id,
                "last_seen": time.strftime("%Y-%m-%d %H:%M:%S")
            })
            print(f"[network_scan] found agent {host} id={device_id}")
        except Exception:
            # host may have port open but not respond to HTTP ping; skip gracefully
            continue

    # optional: save registry file inside backend (can be changed/removed)
    try:
        out_path = os.path.join(os.path.dirname(__file__), "..", "..", "network_scanner_registry.json")
        with open(out_path, "w") as f:
            json.dump(discovered, f, indent=2)
    except Exception:
        pass

    print(f"[network_scan] done — {len(discovered)} agent(s) discovered")
    return discovered


if __name__ == "__main__":
    # quick manual run convenience
    agents = discover_agents()
    print(json.dumps(agents, indent=2))
