import nmap
import json
import socket

def scan_network():
    nm = nmap.PortScanner()
    ip_base = '.'.join(socket.gethostbyname(socket.gethostname()).split('.')[:-1]) + '.0/24'
    print(f"🔍 Scanning network: {ip_base}")
    nm.scan(hosts=ip_base, arguments='-p 5600 --open')

    agents = []
    for host in nm.all_hosts():
        if nm[host].has_tcp(5600) and nm[host]['tcp'][5600]['state'] == 'open':
            print(f"✅ Found agent: {host}:5600")
            agents.append(host)

    with open('active_agents.json', 'w') as f:
        json.dump(agents, f)

    print(f"\n✅ Scan complete. Found {len(agents)} agent(s). Saved to active_agents.json")

if __name__ == "__main__":
    scan_network()


