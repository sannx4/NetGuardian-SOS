# nmap_demo.py
from backend.utils.network_scan import discover_agents
import json

print("\n[demo] Running Nmap-based agent discovery...\n")

# Run the Nmap-based discovery from our backend utility
agents = discover_agents()

# Pretty-print the discovered agents
print(json.dumps(agents, indent=2))

# Display summary
if agents:
    print(f"\n✅ Found {len(agents)} agent(s). Saved to network_scanner_registry.json")
else:
    print("\n⚠️ No agents found. Ensure your IoT agent service is running on port 5600.")
