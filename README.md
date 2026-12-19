# Face-detection

A real-time face analytics system built with computer vision and AI. A FastAPI backend reads a live camera feed, runs MediaPipe Face Landmarker on each frame, and streams the annotated video plus telemetry to a React dashboard over a WebSocket.

## Features

- Live face mesh tracking from a webcam
- Head pose estimation (pitch, yaw, roll)
- Estimated heart rate, stress, focus and anxiety indicators
- Threat score and FPS telemetry
- 3D face mesh overlay and live charts in the browser

## Tech stack

- **Backend:** Python, FastAPI, Uvicorn, OpenCV, MediaPipe, NumPy
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Recharts, Three.js (react-three-fiber), Framer Motion

## Project structure

```
Face-detection/
├── backend /          # FastAPI app and vision engine (folder name has a trailing space)
├── frontend/          # React + Vite dashboard
└── requirements.txt   # Python dependencies
```

## Getting started

### Prerequisites

- Python 3.9+
- Node.js 18+
- A working webcam
- The MediaPipe `face_landmarker.task` model file, downloaded from the [MediaPipe Face Landmarker docs](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker#models). Place it in the same folder as `vision.py`. It is not included in this repository.

### 1. Backend

```bash
pip install -r requirements.txt
```

The FastAPI app is meant to run as `main:app`, with the engine imported from `vision.py` (`from vision import VisionEngine`). Put `main.py` and `vision.py` in the same folder, then start it from there:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

> **Known issue:** in the repository as it stands, the app code is stored at `backend /main.py/vision.py`, which is a file named `vision.py` inside a folder named `main.py`. Until the layout is fixed, copy the contents of that file to `main.py` next to `backend /vision.py` before running the command above.

The API serves on `http://127.0.0.1:8000`:

| Endpoint | Type | Description |
| --- | --- | --- |
| `/` | GET | Health check |
| `/ws/video` | WebSocket | Streams the processed frame and telemetry |

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). The dashboard connects to `ws://127.0.0.1:8000/ws/video`, so start the backend first.

## Troubleshooting

- **Camera error in the dashboard:** the engine tries camera indexes 0, 1 and 2. Close other apps that are using the webcam.
- **Model error:** check that `face_landmarker.task` is next to `vision.py`.
