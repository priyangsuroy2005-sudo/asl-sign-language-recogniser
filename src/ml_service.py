"""Recognition microservice for the MERN version of the app.

The Express backend (mern/server) is the only thing that talks to this service.
It owns the webcam, MediaPipe, the SVM and the LSTM, and text-to-speech, all of
which need Python and the laptop's own hardware. It stores nothing: every typed
letter is sent to Express, which saves it in MongoDB.

Run from the project root:  python src/ml_service.py
"""
import asyncio
import json
import os
import queue
import threading
import urllib.request
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import tts
from camera_worker import CameraWorker
from sign_library import SIGNS

NODE_URL = os.environ.get("NODE_URL", "http://127.0.0.1:5000")
PORT = int(os.environ.get("ML_PORT", "8000"))


class RecognitionForwarder:
    """Sends each typed letter to Express in a background thread.

    The camera thread only puts the letter in a queue, so a slow or stopped
    Node server can never freeze the video. One sender thread keeps the order.
    """

    def __init__(self, url):
        self.url = url
        self.queue = queue.Queue()
        threading.Thread(target=self._loop, daemon=True).start()

    def log(self, label, confidence):
        self.queue.put({"label": str(label), "confidence": float(confidence)})

    def _loop(self):
        while True:
            item = self.queue.get()
            request = urllib.request.Request(
                self.url, data=json.dumps(item).encode(), method="POST",
                headers={"Content-Type": "application/json"},
            )
            try:
                urllib.request.urlopen(request, timeout=3).close()
            except Exception as e:
                print(f"Could not log {item['label']} to the backend: {e}")


forwarder = RecognitionForwarder(f"{NODE_URL}/api/internal/recognitions")
worker = CameraWorker(logger=forwarder.log)


@asynccontextmanager
async def lifespan(app):
    yield
    worker.stop()


app = FastAPI(title="ASL recognition service", lifespan=lifespan)


class SpeakRequest(BaseModel):
    text: str | None = None   # None = speak the current text


@app.post("/camera/start")
def start_camera():
    worker.start()
    return {"running": True}


@app.post("/camera/stop")
def stop_camera():
    worker.stop()
    return {"running": False}


@app.get("/state")
def get_state():
    return worker.get_state()


@app.post("/text/{action}")
def text_action(action: str):
    if action not in ("space", "delete", "clear"):
        raise HTTPException(status_code=400, detail="Unknown action")
    if not worker.running:
        raise HTTPException(status_code=409, detail="Camera is not running")
    worker.send(action)
    return {"ok": True}


@app.post("/speak")
def speak(body: SpeakRequest | None = None):
    text = body.text if body and body.text is not None else worker.get_state()["text"]
    if not text.strip():
        raise HTTPException(status_code=400, detail="Nothing to speak")
    tts.speak(text)
    return {"ok": True}


@app.post("/speak/stop")
def stop_speaking():
    tts.stop()
    return {"ok": True}


@app.get("/signs")
def list_signs():
    return SIGNS


async def mjpeg_stream():
    while worker.running:
        frame = worker.get_jpeg()
        if frame:
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        await asyncio.sleep(0.03)


@app.get("/video")
def video():
    return StreamingResponse(mjpeg_stream(), media_type="multipart/x-mixed-replace; boundary=frame")


if __name__ == "__main__":
    # 127.0.0.1 only: nothing else on the network can reach the webcam.
    uvicorn.run(app, host="127.0.0.1", port=PORT)
