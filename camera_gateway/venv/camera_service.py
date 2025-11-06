# camera_service.py
from flask import Flask, request, jsonify
import cv2, datetime, os, threading

app = Flask(__name__)
SAVE_DIR = "recordings"
os.makedirs(SAVE_DIR, exist_ok=True)

def record_clip(sos_id):
    cap = cv2.VideoCapture(0)        # Use default webcam
    if not cap.isOpened():
        print("❌ Could not access webcam.")
        return

    width  = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*'XVID')

    filename = f"sos_{sos_id}_{datetime.datetime.now():%H%M%S}.avi"
    out_path = os.path.join(SAVE_DIR, filename)
    out = cv2.VideoWriter(out_path, fourcc, 20.0, (width, height))

    print(f"🎥 Recording clip for SOS {sos_id}...")
    frames = 0
    while frames < 100:               # ~5 seconds (20 FPS * 5)
        ret, frame = cap.read()
        if not ret:
            break
        out.write(frame)
        frames += 1

    cap.release()
    out.release()
    print(f"✅ Clip saved: {out_path}")

@app.route("/trigger", methods=["POST"])
def trigger_camera():
    data = request.get_json()
    sos_id = data.get("sos_id", "unknown")

    # record in a separate thread to avoid blocking
    threading.Thread(target=record_clip, args=(sos_id,), daemon=True).start()
    return jsonify({"status": "recording started", "sos_id": sos_id})

if __name__ == "__main__":
    app.run(port=5001)
