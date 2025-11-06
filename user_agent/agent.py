from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

AGENT_ID = "agent-99962"
BACKEND_URL = "http://127.0.0.1:8000"

@app.route("/ping")
def ping():
    return jsonify({"consent": True, "device_id": AGENT_ID})

@app.route("/notify", methods=["POST"])
def notify():
    data = request.json
    sos_id = data.get("sos_id")
    print(f"🚨 SOS Alert received: {sos_id}")

    # simple browser popup
    html = f"""
    <h2>🚨 SOS Alert #{sos_id}</h2>
    <p>SOS nearby — please help if you can.</p>
    <form action="/respond" method="post">
        <input type="hidden" name="sos_id" value="{sos_id}">
        <button type="submit">✅ Help Sent</button>
    </form>
    """
    return html

@app.route("/respond", methods=["POST"])
def respond():
    sos_id = request.form.get("sos_id")
    response_payload = {
        "agent_id": AGENT_ID,
        "sos_id": sos_id,
        "response": "Help is on the way"
    }

    try:
        res = requests.post(f"{BACKEND_URL}/sos/respond", json=response_payload)
        if res.status_code == 200:
            print(f"✅ Response sent to backend for SOS #{sos_id}")
            return f"<h3>✅ Response recorded for SOS #{sos_id}</h3>"
        else:
            print(f"⚠️ Failed to send response: {res.text}")
            return "Failed to send response", 500
    except Exception as e:
        print(f"❌ Error contacting backend: {e}")
        return "Error contacting backend", 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5600)
