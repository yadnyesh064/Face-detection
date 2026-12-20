import json
import os
import sys

os.environ["FACE_DEMO"] = "1"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402


def test_root_and_health():
    with TestClient(app) as client:
        assert client.get("/").json()["status"] == "online"
        health = client.get("/health").json()
        assert health["status"] == "ok"
        assert health["mode"] == "demo"


def test_websocket_streams_frames_and_telemetry():
    with TestClient(app) as client:
        with client.websocket_connect("/ws/video") as ws:
            for _ in range(3):
                data = json.loads(ws.receive_text())
                assert data["image"]  # base64 JPEG
                t = data["telemetry"]
                assert t["mode"] == "demo"
                assert t["faces_detected"] == 1
                assert len(t["mesh_points"]) == 478
                assert set(t["head_pose"]) == {"pitch", "yaw", "roll"}
                assert set(t["emotions"]) == {"stress", "focus", "anxiety"}
                assert t["system_error"] is None
