# Face-detection

**A real-time face analytics dashboard: a FastAPI backend runs MediaPipe Face Landmarker on a live webcam feed and streams the annotated video and telemetry to a React dashboard over a WebSocket.**

<p align="center">
  <a href="docs/media/dashboard.png"><img src="docs/media/dashboard.png" alt="Face Analytics Dashboard running in demo mode" width="100%"></a>
</p>
<p align="center"><em>The dashboard running in demo mode (simulated data, no camera needed).</em></p>

> **Read this first: what is real and what is simulated.**
> Face mesh tracking (478 landmarks), head pose and FPS come from the camera.
> **Heart rate, stress, focus, anxiety and the threat index are simulated placeholder values**, not measurements. The dashboard marks each of those panels with a **Simulated** badge. Do not use this project for any medical, security or safety decision.

## Contents

- [What it does](#what-it-does)
- [Demo and screenshots](#demo-and-screenshots)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Tests and checks](#tests-and-checks)
- [Known limits](#known-limits)
- [Troubleshooting](#troubleshooting)

## What it does

| Feature | Source | Status |
| --- | --- | --- |
| Live webcam capture with annotated video stream | OpenCV | Implemented |
| 478-point face mesh | MediaPipe Face Landmarker | Implemented (needs the model file) |
| Head pose (pitch, yaw, roll) | OpenCV `solvePnP` on six landmarks | Implemented, approximate (see [Known limits](#known-limits)) |
| 3D face mesh overlay and live charts | React, Three.js, Recharts | Implemented |
| Connection status, auto-reconnect, readable error panel | React | Implemented |
| Demo mode with no camera or model | Synthetic wireframe head | Implemented |
| Heart rate, stress, focus, anxiety | Random / synthetic values | **Simulated**, not measured |
| Threat index and event log | Random / synthetic values | **Simulated**, not measured |

## Demo and screenshots

<p align="center">
  <a href="docs/media/demo.mp4"><img src="docs/media/demo.gif" alt="Demo: the dashboard streaming simulated data while the head turns" width="90%"></a>
</p>
<p align="center"><em>Demo mode: a synthetic wireframe head turns while head pose, charts and the event log update live. <a href="docs/media/demo.mp4">Watch the MP4</a>. This is a screen recording of the real dashboard fed by the built-in demo engine, not footage of a person.</em></p>

<p align="center">
  <a href="docs/media/feed-3d-mesh.png"><img src="docs/media/feed-3d-mesh.png" alt="Video feed with the 3D point-cloud mesh overlay" width="48%"></a>
  <a href="docs/media/camera-error-state.png"><img src="docs/media/camera-error-state.png" alt="Error panel shown when the model file and camera are missing" width="48%"></a>
</p>
<p align="center"><em>Left: video feed with the 3D mesh overlay (demo mode). Right: what the dashboard shows in camera mode when the model file and webcam are missing.</em></p>

> The screenshots and video were captured from **demo mode** because no webcam or model file was available when they were recorded. Real-camera output will look different: it shows your own video with the detected mesh on top.

## How it works

```
 webcam ──► OpenCV ──► MediaPipe Face Landmarker ──► landmarks (478 points)
                                                        │
                       head pose (solvePnP) ◄───────────┤
                       simulated vitals / threat score ◄┘
                                                        │
              FastAPI  /ws/video  (JPEG frame + JSON telemetry)
                                                        │
                                  React dashboard (charts, 3D mesh, event log)
```

Each WebSocket message is JSON: `{ "image": "<base64 JPEG>", "telemetry": { ... } }`. The telemetry object includes `mode` (`camera` or `demo`) and a `simulated` list naming every field that is not measured.

## Repository layout

| Path | What it holds |
| --- | --- |
| `backend/main.py` | FastAPI app: `/`, `/health`, and the `/ws/video` WebSocket |
| `backend/vision.py` | `VisionEngine`: camera capture, MediaPipe landmarks, telemetry |
| `backend/head_pose.py` | Head pose estimation from landmarks (unit tested) |
| `backend/demo.py` | `DemoEngine`: camera-free simulated source |
| `backend/download_model.py` | Downloads the MediaPipe model file |
| `backend/tests/` | pytest suite |
| `frontend/` | React 19 + TypeScript + Vite + Tailwind dashboard |
| `docs/media/` | Screenshots and demo video used in this README |
| `requirements.txt`, `requirements-dev.txt` | Python dependencies (runtime, and runtime plus tests) |

## Quick start

You need Python 3.10+ and Node.js 20+.

### 1. Try it in demo mode (no camera, no model)

```bash
# terminal 1: backend
pip install -r requirements.txt
cd backend
FACE_DEMO=1 python main.py          # Windows PowerShell: $env:FACE_DEMO=1; python main.py

# terminal 2: frontend
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). You should see the **Demo Mode** badge and a turning wireframe head.

### 2. Run with your webcam

```bash
cd backend
python download_model.py            # fetches face_landmarker.task
python main.py
```

Then start the frontend as above. If the download is blocked, get the model from the [MediaPipe Face Landmarker page](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker#models) and save it as `backend/face_landmarker.task`.

The API serves on `http://127.0.0.1:8000`:

| Endpoint | Type | Description |
| --- | --- | --- |
| `/` | GET | Liveness check |
| `/health` | GET | `ok` or `degraded`, the current mode, and any engine error |
| `/ws/video` | WebSocket | Streams frames and telemetry |

## Configuration

Backend environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `FACE_DEMO` | off | `1` uses the simulated demo engine |
| `HOST` / `PORT` | `127.0.0.1` / `8000` | Bind address. The default is local-only; set `HOST=0.0.0.0` only if you understand the exposure |
| `CORS_ORIGINS` | the Vite dev URLs | Comma-separated allowed origins |
| `FACE_MODEL_PATH` | `backend/face_landmarker.task` | Model file location |
| `CAMERA_INDEX` | probe 0, 1, 2 | Force a single camera index |

Frontend: copy `frontend/.env.example` to `frontend/.env.local` and set `VITE_WS_URL` to point at a different backend.

## Tests and checks

```bash
pip install -r requirements-dev.txt
cd backend && python -m pytest -q          # 13 tests

cd ../frontend
npm run lint
npm run build                              # runs tsc, then vite build
```

The backend tests cover head pose recovery (known angles are projected and recovered within 3 degrees), the demo WebSocket stream, and clean error reporting when the model and camera are missing. GitHub Actions runs the same checks on every push and pull request.

## Known limits

- **Not tested against a real webcam in this repo's development environment.** The camera path, MediaPipe inference and the real head pose values were not run on live video there. Head pose is verified mathematically (synthetic landmarks), not against a person.
- **Head pose is approximate.** It uses a generic 3D face model and a guessed camera matrix, so expect a few degrees of error. Sign conventions are documented in `backend/head_pose.py`.
- **Vital signs, emotions and threat score are simulated.** There is no rPPG or emotion model behind them.
- **One face at a time** (`num_faces=1`).
- **No authentication on the WebSocket.** Run it locally; do not expose it to a network without adding access control.
- **The frontend bundle is large** (about 1.5 MB, mostly Three.js). Code-splitting the 3D view is a possible next step.

## Troubleshooting

- **"MODEL ERROR" in the dashboard:** run `python download_model.py` in `backend/`, or set `FACE_MODEL_PATH`.
- **"CAMERA ERROR":** close other apps using the webcam, or set `CAMERA_INDEX`.
- **Dashboard stuck on "Connecting":** make sure the backend is running and `VITE_WS_URL` matches its address. The dashboard retries automatically with backoff.
- **WebSocket errors on startup:** install dependencies from `requirements.txt` (it uses `uvicorn[standard]`, which includes WebSocket support).
