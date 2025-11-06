# parse_nmap_xml.py
import xmltodict, json, sys, pathlib

def parse_scan(xml_path="scan.xml", agent_port=5600):
    xml_path = pathlib.Path(xml_path)
    if not xml_path.exists():
        print(f"❌ ERROR: {xml_path} not found")
        return []
    doc = xmltodict.parse(xml_path.read_text())
    hosts = []
    nmaprun = doc.get("nmaprun") or {}
    host_entries = nmaprun.get("host") or []
    if not isinstance(host_entries, list):
        host_entries = [host_entries]

    for h in host_entries:
        # Get IPv4 address
        addr = None
        addresses = h.get("address") or []
        if isinstance(addresses, dict):
            addresses = [addresses]
        for a in addresses:
            if a.get("@addrtype") == "ipv4":
                addr = a.get("@addr")

        ports = h.get("ports", {}).get("port", []) or []
        if isinstance(ports, dict):
            ports = [ports]
        for p in ports:
            if str(p.get("@portid")) == str(agent_port):
                state = p.get("state", {}).get("@state")
                if state == "open":
                    service = p.get("service", {}).get("@name")
                    hosts.append({
                        "ip": addr,
                        "port": int(agent_port),
                        "state": state,
                        "service": service
                    })
    return hosts


if __name__ == "__main__":
    xml = sys.argv[1] if len(sys.argv) > 1 else "scan.xml"
    parsed = parse_scan(xml)
    print(json.dumps(parsed, indent=2))
