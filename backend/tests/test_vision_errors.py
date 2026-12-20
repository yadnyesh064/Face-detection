"""The real engine must report problems to the UI instead of crashing."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vision import VisionEngine  # noqa: E402


def test_missing_model_and_camera_reported(monkeypatch, tmp_path):
    monkeypatch.setenv("FACE_MODEL_PATH", str(tmp_path / "missing.task"))
    monkeypatch.setenv("CAMERA_INDEX", "99")  # no such camera
    engine = VisionEngine()
    try:
        image, telemetry = engine.process_frame()
        assert image is None
        assert telemetry["mode"] == "camera"
        assert "MODEL ERROR" in telemetry["system_error"]
        assert "download_model.py" in telemetry["system_error"]
        assert "CAMERA ERROR" in telemetry["system_error"]
        assert telemetry["faces_detected"] == 0
    finally:
        engine.release()
