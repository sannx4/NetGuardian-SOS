import json, os, requests, streamlit as st
from datetime import datetime

st.set_page_config(page_title="NetGuardian SOS Dashboard", layout="wide")

REGISTRY_FILE = os.path.join(os.path.dirname(__file__), "..", "network_scanner_registry.json")
BACKEND_URL = "http://127.0.0.1:8000"

st.title("🛡️ NetGuardian SOS Dashboard")

# Section: Nmap agent registry
st.header("🛰️ Discovered Agents")
if os.path.exists(REGISTRY_FILE):
    with open(REGISTRY_FILE, "r") as f:
        agents = json.load(f)
    if len(agents) == 0:
        st.warning("No agents discovered yet. Run `python network_scanner/nmap_demo.py`.")
    else:
        st.dataframe(agents, use_container_width=True)
else:
    st.error("Registry file not found. Run your nmap_demo first!")

# Section: Trigger SOS
st.header("🚨 Trigger SOS Alert")
device_id = st.text_input("Enter Device ID", "demo-device-001")
if st.button("Trigger SOS 🚨"):
    try:
        resp = requests.post(f"{BACKEND_URL}/sos/trigger", json={"device_id": device_id})
        if resp.ok:
            result = resp.json()
            st.success(f"SOS #{result['sos_id']} triggered!")
            st.json(result)
        else:
            st.error(f"Backend error: {resp.text}")
    except Exception as e:
        st.error(f"Failed to reach backend: {e}")

# Section: Logs
st.header("📜 Recent SMS Notifications")
DB_PATH = os.path.join(os.path.dirname(__file__), "sos.db")

if os.path.exists(DB_PATH):
    import sqlite3
    conn = sqlite3.connect(DB_PATH)
    df = None
    try:
        df = st.dataframe(
            conn.execute("SELECT sos_id, phone_number, delivered, provider_response FROM sms_notifications ORDER BY sent_at DESC LIMIT 10").fetchall(),
            use_container_width=True
        )
    except Exception as e:
        st.warning(f"No SMS records found or query failed: {e}")
    conn.close()
else:
    st.warning("Database file not found.")
