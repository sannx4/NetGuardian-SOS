from fastapi import FastAPI, Request

app = FastAPI()

@app.post("/trigger")
async def trigger_camera(request: Request):
    data = await request.json()
    sos_id = data.get("sos_id", "unknown")
    print(f"[camera_mock] 🎥 Simulated recording for SOS {sos_id}")

    # Simulate snapshot/video path
    return {"video_path": f"/videos/sos_{sos_id}_clip.mp4"}

# Run with:
# uvicorn backend.camera_mock:app --port 5001 --reload
