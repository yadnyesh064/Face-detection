"""FastAPI server that streams processed camera frames and telemetry.

Environment variables:
    FACE_DEMO       "1" to use the simulated demo engine (no camera or model needed)
    HOST / PORT     bind address, default 127.0.0.1:8000
    CORS_ORIGINS    comma-separated allowed origins, default the Vite dev server
    FACE_MODEL_PATH path to face_landmarker.task (default: next to vision.py)
    CAMERA_INDEX    force one camera index instead of probing 0, 1, 2
"""

import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("VisionAPI")

DEMO = os.environ.get("FACE_DEMO", "").lower() in {"1", "true", "yes"}
CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]
FRAME_INTERVAL = 0.01  # seconds between frames (the engine paces itself too)


def create_engine():
    """Build the demo engine or the real camera engine."""
    if DEMO:
        from demo import DemoEngine

        return DemoEngine()
    from vision import VisionEngine

    return VisionEngine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = None
    app.state.lock = asyncio.Lock()  # one frame read at a time
    try:
        app.state.engine = await asyncio.to_thread(create_engine)
        logger.info("Vision engine ready (mode=%s).", "demo" if DEMO else "camera")
    except Exception as e:
        logger.error("Failed to start vision engine: %s", e)

    yield

    if app.state.engine:
        app.state.engine.release()
    logger.info("Vision engine shut down.")


app = FastAPI(title="Face Analytics API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"status": "online", "message": "Vision API is reachable"}


@app.get("/health")
async def health():
    engine = app.state.engine
    error = getattr(engine, "error_message", None) if engine else "engine not started"
    return {
        "status": "ok" if engine and not error else "degraded",
        "mode": "demo" if DEMO else "camera",
        "error": error,
    }


@app.websocket("/ws/video")
async def websocket_video_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("Client connected to video stream.")
    engine = websocket.app.state.engine

    try:
        while True:
            payload = {"image": None, "telemetry": None}

            if engine:
                try:
                    # Camera reads block, so keep them off the event loop.
                    async with websocket.app.state.lock:
                        frame_base64, telemetry = await asyncio.to_thread(engine.process_frame)
                    payload["image"] = frame_base64
                    payload["telemetry"] = telemetry
                except Exception as e:
                    logger.error("Error in processing frame: %s", e)
                    payload["telemetry"] = {"system_error": f"Internal Process Error: {e}"}
            else:
                payload["telemetry"] = {"system_error": "Vision engine not initialized."}

            # Send even without an image so errors reach the UI.
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(FRAME_INTERVAL)

    except WebSocketDisconnect:
        logger.info("Client disconnected from video stream.")
    except Exception as e:
        logger.error("WebSocket processing error: %s", e)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
    )
