# backend/main.py
import os, json, time, requests, hmac, hashlib
from datetime import datetime
from fastapi import FastAPI, Request, Body, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

# 🧩 Load environment from root .env
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(dotenv_path)

# ✅ Import models *before* calling init_db()
from backend.models import (
    SOSEvent,
    Notification,
    Agent,
    SMSNotification,
    SessionLocal,
    init_db,    # <-- this is the key
)

# ✅ Initialize DB before routes
init_db()

# ✅ Create FastAPI app AFTER init_db
app = FastAPI(title="NetGuardian SOS - Backend")

# Now continue with imports below
from backend.utils.network_scan import discover_agents
from backend.utils.telegram_notify import send_telegram_alert



# ----------------------------------------------------------------------------
# 🚨 SOS Request model (with GPS + snapshot)
# ----------------------------------------------------------------------------
class SOSRequest(BaseModel):
    device_id: str
    latitude: float | None = None
    longitude: float | None = None
    snapshot_url: str | None = None


# ----------------------------------------------------------------------------
# 🚨 SOS Trigger endpoint
# ----------------------------------------------------------------------------
@app.post("/sos/trigger")
def trigger_sos(payload: SOSRequest):
    db = SessionLocal()
    try:
        # 1️⃣ Record SOS event
        sos = SOSEvent(device_id=payload.device_id, timestamp=datetime.utcnow())
        db.add(sos)
        db.commit()
        db.refresh(sos)

        # 2️⃣ Update agent info (GPS + snapshot)
        agent = db.query(Agent).filter(Agent.device_id == payload.device_id).first()
        if agent:
            agent.latitude = payload.latitude
            agent.longitude = payload.longitude
            agent.snapshot_url = payload.snapshot_url
            agent.last_seen = datetime.utcnow()
            db.commit()

        # 3️⃣ Prepare Telegram message
        msg = f"🚨 *SOS #{sos.id} triggered*\n📱 Device: `{payload.device_id}`"
        if payload.latitude and payload.longitude:
            msg += f"\n📍 [View on Map](https://www.google.com/maps?q={payload.latitude},{payload.longitude})"
        if payload.snapshot_url:
            msg += "\n📸 Snapshot attached"

        # 4️⃣ Send Telegram alert
        send_telegram_alert(msg, snapshot_url=payload.snapshot_url,
                            lat=payload.latitude, lon=payload.longitude)

        # 5️⃣ Broadcast to discovered agents (optional)
        agents = discover_agents()
        for agent_info in agents:
            ip = agent_info.get("ip")
            port = agent_info.get("port", 5600)
            url = f"http://{ip}:{port}/notify"
            try:
                requests.post(url, json={"sos_id": sos.id, "message": "SOS nearby!"}, timeout=3)
            except Exception:
                pass

        return {
            "status": "ok",
            "sos_id": sos.id,
            "latitude": payload.latitude,
            "longitude": payload.longitude,
            "snapshot_url": payload.snapshot_url
        }

    finally:
        db.close()


# ----------------------------------------------------------------------------
# Health check route
# ----------------------------------------------------------------------------
@app.get("/")
def root():
    return {"message": "NetGuardian SOS Backend running ✅"}



# ---------------------------------------------------------------------
# ✅ Load .env file from project root
# ---------------------------------------------------------------------
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(dotenv_path)
FAST2SMS_KEY = os.getenv("FAST2SMS_KEY")
print("[env] FAST2SMS_KEY loaded:", bool(FAST2SMS_KEY))

# ---------------------------------------------------------------------
# ✅ Imports after env setup
# ---------------------------------------------------------------------
from backend.models import (
    SOSEvent,
    SessionLocal,
    Notification,
    Agent,
    SMSNotification,
    init_db,
)
from backend.sms_utils import send_sms_fast2sms
from backend.utils.network_scan import discover_agents

# ---------------------------------------------------------------------
# ✅ Registry loader for discovered agents
# ---------------------------------------------------------------------
REGISTRY_FILE = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "network_scanner", "registered_agents.json")
)

def load_agents():
    try:
        with open(REGISTRY_FILE, "r") as f:
            agents = json.load(f)
            return [a for a in agents if a.get("ip")]
    except FileNotFoundError:
        print("[load_agents] ⚠️ registered_agents.json not found")
        return []
    except json.JSONDecodeError:
        print("[load_agents] ⚠️ Could not parse registered_agents.json")
        return []

# ---------------------------------------------------------------------
# ✅ Notify helper for HTTP broadcast
# ---------------------------------------------------------------------
def notify_agent(agent: dict, sos_id: int, message: str = "Emergency nearby"):
    ip = agent.get("ip")
    port = agent.get("port", 5600)
    url = f"http://{ip}:{port}/notify"
    payload = {"sos_id": sos_id, "message": message}
    try:
        r = requests.post(url, json=payload, timeout=3)
        if r.ok:
            print(f"[notify] ✅ sent to {ip}:{port}")
            return True
        else:
            print(f"[notify] ⚠️ failed to deliver to {ip}:{port}")
            return False
    except Exception as e:
        print(f"[notify] ❌ error contacting {ip}:{port} — {e}")
        return False

# ---------------------------------------------------------------------
# ✅ Human-readable reason generator
# ---------------------------------------------------------------------
def explain_trigger_reason(agent_found, db_agent, sms_consent, sms_sent):
    if not agent_found:
        return "❌ Skipped — device not reachable on network"
    if not db_agent:
        return "❌ Skipped — device not registered in database"
    if not sms_consent:
        return "❌ Skipped — user has not consented to SMS alerts"
    if sms_sent:
        return "✅ Triggered — reachable and consented"
    return "⚠️ Attempted — SMS send failed or rate-limited"

# Initialize database
init_db()

app = FastAPI(title="NetGuardian SOS - Backend")

# ---------------------------------------------------------------------
# ✅ CONFIGURATION
# ---------------------------------------------------------------------
CAMERA_SERVICE_URL = os.environ.get("CAMERA_SERVICE_URL", "http://127.0.0.1:5001/trigger")
NOTIFY_SECRET = os.environ.get("NOTIFY_SECRET", "supersecret_demo").encode()
ACK_TIMEOUT = int(os.environ.get("ACK_TIMEOUT", "10"))

# ---------------------------------------------------------------------
# ✅ HMAC Helper
# ---------------------------------------------------------------------
def sign_payload(payload: dict) -> str:
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    return hmac.new(NOTIFY_SECRET, body.encode(), hashlib.sha256).hexdigest()

# ---------------------------------------------------------------------
# ✅ RESPONSE ENDPOINT (Agents)
# ---------------------------------------------------------------------
@app.post("/sos/respond")
async def sos_respond(request: Request):
    data = await request.json()
    sos_id = data.get("sos_id")
    agent_id = data.get("agent_id")
    response_text = data.get("response")

    db = SessionLocal()
    notif = db.query(Notification).filter(
        Notification.sos_id == sos_id,
        Notification.target_device_id == agent_id
    ).first()

    if notif:
        notif.responded = True
        notif.response = response_text
        db.commit()
        print(f"✅ Agent {agent_id} responded to SOS #{sos_id}")
        send_telegram_alert(f"✅ Agent {agent_id} responded to SOS #{sos_id}")
        db.close()
        return {"status": "ok", "message": "Response recorded"}
    else:
        db.close()
        return {"status": "error", "message": "No matching notification"}

# ---------------------------------------------------------------------
# ✅ MAIN SOS TRIGGER ENDPOINT
# ---------------------------------------------------------------------
class SOSRequest(BaseModel):
    device_id: str

@app.post("/sos/trigger")
def trigger_sos(payload: SOSRequest):
    db = SessionLocal()
    try:
        # 1️⃣ Create SOS event
        sos = SOSEvent(device_id=payload.device_id, timestamp=datetime.utcnow())
        db.add(sos)
        db.commit()
        db.refresh(sos)

        # 🔔 Telegram Alert (Immediate)
        try:
            alert_msg = (
                f"🚨 *NetGuardian SOS Triggered!* 🚨\n"
                f"Device ID: {payload.device_id}\n"
                f"SOS ID: {sos.id}\n"
                f"Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
                f"Status: Initial broadcast started."
            )
            send_telegram_alert(alert_msg)
            print(f"[telegram] ✅ Alert sent for SOS #{sos.id}")
        except Exception as e:
            print(f"[telegram] ⚠️ Telegram alert failed: {e}")

        # 2️⃣ Trigger camera service
        camera_ok = False
        video_path = None
        try:
            resp = requests.post(CAMERA_SERVICE_URL, json={"sos_id": sos.id}, timeout=8)
            camera_ok = resp.ok
            if resp.ok:
                try:
                    video_path = resp.json().get("video_path")
                    send_telegram_alert(f"📸 Camera service triggered for SOS #{sos.id}")
                except Exception:
                    video_path = None
        except Exception:
            camera_ok = False

        if video_path:
            db_sos = db.query(SOSEvent).filter(SOSEvent.id == sos.id).first()
            db_sos.video_path = video_path
            db.commit()

        # 3️⃣ Load known agents
        agents = load_agents()
        results_log = []

        for agent in agents:
            device_id = agent.get("device_id")
            ip = agent.get("ip")
            port = agent.get("port", 5600)
            agent_found = True if ip else False
            db_agent = db.query(Agent).filter(Agent.device_id == device_id).first()

            sms_consent = bool(getattr(db_agent, "consent_sms", False)) if db_agent else False
            phone_number = getattr(db_agent, "phone_number", None) if db_agent else None
            sms_sent = False

            # Notify agent via API
            delivered = notify_agent(agent, sos.id, message=f"SOS #{sos.id} nearby — please assist if possible.")
            notif = Notification(
                sos_id=sos.id,
                target_device_id=device_id,
                target_ip=ip,
                delivered=bool(delivered),
                responded=False
            )
            db.add(notif)
            db.commit()

            # Send SMS to consenting agents
            agents_sms = db.query(Agent).filter(Agent.consent_sms == True).all()
            for sms_agent in agents_sms:
                if sms_agent.phone_number:
                    msg = f"🚨 SOS #{sos.id} triggered nearby! Device: {payload.device_id}"
                    res = send_sms_fast2sms(sms_agent.phone_number, msg)
                    sms_record = SMSNotification(
                        sos_id=sos.id,
                        agent_id=sms_agent.id,
                        phone_number=sms_agent.phone_number,
                        delivered=res.get("ok", False),
                        provider_response=str(res)
                    )
                    db.add(sms_record)
            db.commit()
            print(f"[sms] ✅ Sent alerts to {len(agents_sms)} consenting agents")
            send_telegram_alert(f"📡 Network broadcast complete for SOS #{sos.id} — {len(agents_sms)} agents notified.")

            if sms_consent and phone_number:
                sms_sent = True

            reason = explain_trigger_reason(agent_found, db_agent, sms_consent, sms_sent)
            results_log.append({
                "device_id": device_id,
                "phone": phone_number,
                "reachable": agent_found,
                "consent_sms": sms_consent,
                "reason": reason
            })

        return {
            "status": "ok",
            "sos_id": sos.id,
            "camera_triggered": camera_ok,
            "explanations": results_log
        }

    finally:
        db.close()

# ---------------------------------------------------------------------
# ✅ Agent Management Endpoints
# ---------------------------------------------------------------------
@app.post("/agent/respond")
def agent_respond(payload: dict):
    sos_id = payload.get("sos_id")
    device_id = payload.get("device_id")
    response = payload.get("response")
    db = SessionLocal()
    try:
        notif = db.query(Notification).filter(
            Notification.sos_id == sos_id,
            Notification.target_device_id == device_id
        ).first()
        if notif:
            notif.responded = True
            notif.response = response
            notif.response_at = datetime.utcnow()
            db.commit()
            send_telegram_alert(f"🟢 Agent {device_id} acknowledged SOS #{sos_id}")
        return {"status": "ok"}
    finally:
        db.close()

@app.post("/agent/register")
def agent_register(payload: dict = Body(...)):
    device_id = payload.get("device_id")
    phone = payload.get("phone_number")
    consent = bool(payload.get("consent_sms", False))

    db = SessionLocal()
    try:
        agent = db.query(Agent).filter(Agent.device_id == device_id).first()
        if not agent:
            agent = Agent(device_id=device_id, phone_number=phone, consent_sms=consent, last_seen=datetime.utcnow())
            db.add(agent)
        else:
            agent.phone_number = phone
            agent.consent_sms = consent
            agent.last_seen = datetime.utcnow()
            if not consent:
                agent.opt_out_at = datetime.utcnow()
        db.commit()
        send_telegram_alert(f"🆕 Agent {device_id} registered (SMS consent={consent})")
        return {"status": "ok", "device_id": device_id}
    finally:
        db.close()

@app.post("/agent/optout")
def agent_optout(payload: dict = Body(...)):
    device_id = payload.get("device_id")
    db = SessionLocal()
    try:
        agent = db.query(Agent).filter(Agent.device_id == device_id).first()
        if agent:
            agent.consent_sms = False
            agent.opt_out_at = datetime.utcnow()
            db.commit()
            send_telegram_alert(f"🚫 Agent {device_id} opted out of SMS alerts")
        return {"status": "ok"}
    finally:
        db.close()
