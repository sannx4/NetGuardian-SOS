# network_scanner/scan_on_demand.py
import nmap
import socket
import requests
import json
import time
from typing import List, Dict

AGENT_PORT = int(__import__("os").environ.get("AGENT_PORT", 5600))
PING_PATH = "/ping"
SCAN_TIMEOUT = 3  # seconds for ping request

def get_local_subnet() -> str:
    """Find your local subnet dynamically (e.g. 192.168.1.0/24)."""
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "127.0.0.1"
    base = ".".join(local_ip.split(".")[:-1]) + ".0/24"
    return base

def discover_agents() -> List[Dict]:
    """Scan LAN using nmap and detect active agents (with consent=True)."""
    subnet = get_local_subnet()
    nm = nmap.PortScanner()
    print(f"[scanner] 🔍 scanning {subnet} for agents on port {AGENT_PORT} ...")
    try:
        nm.scan(hosts=subnet, arguments=f"-p {AGENT_PORT} --open -T4")
    except Exception as e:
        print("[scanner] nmap error:", e)
        return []

    agents = []
    for host in nm.all_hosts():
        try:
            url = f"http://{host}:{AGENT_PORT}{PING_PATH}"
            r = requests.get(url, timeout=SCAN_TIMEOUT)
            if r.ok:
                j = r.json()
                if j.get("consent", True):
                    agents.append({
                        "ip": host,
                        "port": AGENT_PORT,
                        "device_id": j.get("device_id"),
                        "last_seen": time.strftime("%Y-%m-%d %H:%M:%S")
                    })
                    print(f"[scanner] ✅ found agent {host} id={j.get('device_id')}")
        except Exception:
            pass

    with open("registered_agents.json", "w") as f:
        json.dump(agents, f, indent=2)

    print(f"[scanner] ✅ done — {len(agents)} agent(s) found")
    return agents

if __name__ == "__main__":
    discover_agents()
