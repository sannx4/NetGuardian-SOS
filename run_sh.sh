#!/bin/bash
# ============================================
#  NetGuardian SOS - Full System Launcher
#  Author: Sanjay M
#  Description: Launches Nmap discovery, camera,
#  backend (FastAPI), and Streamlit dashboard.
# ============================================

echo "🚀 Launching NetGuardian SOS Demonstration..."
sleep 1

# 1️⃣ Activate environment
echo "📦 Activating virtual environment..."
source .venv/bin/activate

# 2️⃣ Run Nmap network discovery
echo "🛰️ Scanning local network for active agents..."
python -m network_scanner.nmap_demo

# 3️⃣ Start camera service in new terminal tab
echo "🎥 Starting Camera Service..."
osascript -e 'tell application "Terminal" to do script "cd ~/NetGuardian-SOS-Core && source .venv/bin/activate && python backend/camera_service.py"'
sleep 2

# 4️⃣ Start backend in another terminal tab
echo "⚙️ Starting FastAPI Backend..."
osascript -e 'tell application "Terminal" to do script "cd ~/NetGuardian-SOS-Core && source .venv/bin/activate && uvicorn backend.main:app --reload"'
sleep 3

# 5️⃣ Launch Streamlit dashboard
echo "📊 Launching Dashboard..."
streamlit run backend/ui_dashboard.py

echo "✅ All systems running!"
echo "👉 Visit http://localhost:8501 to view the dashboard."
echo "👉 FastAPI is running on http://127.0.0.1:8000"
echo "👉 Camera service on http://127.0.0.1:5001"
