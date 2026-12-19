"""Demo engine: a camera-free stand-in for VisionEngine.

It renders a synthetic wireframe head and emits telemetry in the same shape
as the real engine, so the dashboard can be tried without a webcam or the
MediaPipe model file. Everything it produces is SIMULATED; it performs no
face detection. Enable it with ``FACE_DEMO=1``.
"""

from __future__ import annotations

import base64
import math
import time

import cv2
import numpy as np

from head_pose import rotation_from_euler

WIDTH, HEIGHT = 640, 480
NUM_POINTS = 478  # same count as the MediaPipe face mesh


ROWS, COLS = 26, 18  # latitude / longitude grid of the wireframe head
GRID_START = 2  # indexes 0 and 1 are reserved (1 = nose tip, like MediaPipe)
FEATURE_START = GRID_START + ROWS * COLS  # 8 extra feature points follow the grid
FEATURES = {  # name -> (x, y, z) in head space, used to draw eyes and mouth
    "eye_r_outer": (-0.075, -0.06, -0.105),
    "eye_r_inner": (-0.025, -0.055, -0.125),
    "eye_l_inner": (0.025, -0.055, -0.125),
    "eye_l_outer": (0.075, -0.06, -0.105),
    "mouth_r": (-0.045, 0.09, -0.115),
    "mouth_l": (0.045, 0.09, -0.115),
    "brow_r": (-0.05, -0.1, -0.12),
    "brow_l": (0.05, -0.1, -0.12),
}


def _build_mesh() -> np.ndarray:
    """A wireframe head: front half of an ellipsoid with a nose bump."""
    theta = np.linspace(-math.radians(78), math.radians(78), COLS)  # left-right
    phi = np.linspace(-math.radians(76), math.radians(76), ROWS)  # up-down
    grid = []
    for p in phi:
        for t in theta:
            x = 0.17 * math.cos(p) * math.sin(t)
            y = 0.23 * math.sin(p)
            z = -0.12 * math.cos(p) * math.cos(t)  # negative z = towards camera
            bump = math.exp(-((x / 0.035) ** 2 + ((y - 0.02) / 0.06) ** 2))
            grid.append((x, y, z - 0.05 * bump))
    pts = [(0.0, 0.0, -0.12), (0.0, 0.02, -0.19)] + grid + list(FEATURES.values())
    assert len(pts) == NUM_POINTS, len(pts)
    return np.array(pts)


class DemoEngine:
    mode = "demo"

    def __init__(self) -> None:
        self.error_message: str | None = None
        self._mesh = _build_mesh()
        self._t0 = time.time()
        self._last = self._t0
        self._fps = 30.0

    def process_frame(self):
        now = time.time()
        t = now - self._t0
        dt = now - self._last
        self._last = now
        if dt > 0:
            self._fps = 0.9 * self._fps + 0.1 * (1.0 / dt)

        # Smooth, slow head motion.
        pitch = 8 * math.sin(t * 0.7)
        yaw = 24 * math.sin(t * 0.45)
        roll = 6 * math.sin(t * 0.9 + 1.0)
        rot = rotation_from_euler(pitch, yaw, roll)
        pts = (self._mesh @ rot.T) + np.array([0.5, 0.5, 0.0])

        telemetry = {
            "mode": "demo",
            "simulated": ["heart_rate", "emotions", "threat_score", "head_pose", "mesh_points"],
            "fps": int(round(self._fps)),
            "faces_detected": 1,
            "threat_score": round(5.5 + 3.0 * math.sin(t * 0.6) + 1.2 * math.sin(t * 2.1), 1),
            "heart_rate": round(72 + 5 * math.sin(t * 0.35) + 1.5 * math.sin(t * 1.7), 1),
            "emotions": {
                "stress": round(0.22 + 0.12 * math.sin(t * 0.3), 2),
                "focus": round(0.82 + 0.08 * math.sin(t * 0.5 + 2), 2),
                "anxiety": round(0.14 + 0.06 * math.sin(t * 0.8 + 1), 2),
            },
            "head_pose": {"pitch": round(pitch, 1), "yaw": round(yaw, 1), "roll": round(roll, 1)},
            "mesh_points": [
                {"x": float(p[0]), "y": float(p[1]), "z": float(p[2])} for p in pts
            ],
            "system_error": None,
        }
        return self._render(pts), telemetry

    def _render(self, pts: np.ndarray) -> str | None:
        img = np.full((HEIGHT, WIDTH, 3), (24, 20, 18), dtype=np.uint8)
        for gx in range(0, WIDTH, 40):
            cv2.line(img, (gx, 0), (gx, HEIGHT), (34, 30, 28), 1)
        for gy in range(0, HEIGHT, 40):
            cv2.line(img, (0, gy), (WIDTH, gy), (34, 30, 28), 1)

        xy = (pts[:, :2] * (WIDTH, HEIGHT)).astype(int)

        def shade(z: float, base: int) -> tuple[int, int, int]:
            v = int(np.clip(base - z * 500, 60, 255))
            return (v, v, v)

        # Wireframe: connect neighbours on the latitude/longitude grid.
        for r in range(ROWS):
            for c in range(COLS):
                i = GRID_START + r * COLS + c
                for j in ((i + 1) if c + 1 < COLS else None, (i + COLS) if r + 1 < ROWS else None):
                    if j is not None:
                        cv2.line(img, tuple(xy[i]), tuple(xy[j]), shade(pts[i][2], 70), 1, cv2.LINE_AA)

        # Eyes and mouth markers.
        f = {name: tuple(xy[FEATURE_START + k]) for k, name in enumerate(FEATURES)}
        for a_, b_ in (("eye_r_outer", "eye_r_inner"), ("eye_l_inner", "eye_l_outer"),
                       ("mouth_r", "mouth_l"), ("brow_r", "brow_l")):
            cv2.line(img, f[a_], f[b_], (255, 190, 90), 2, cv2.LINE_AA)
        for name in ("eye_r_outer", "eye_r_inner", "eye_l_inner", "eye_l_outer"):
            cv2.circle(img, f[name], 3, (255, 190, 90), -1, cv2.LINE_AA)

        nx, ny = xy[1]
        cv2.circle(img, (nx, ny), 4, (255, 120, 40), -1, cv2.LINE_AA)
        cv2.rectangle(img, (nx - 20, ny - 20), (nx + 20, ny + 20), (200, 200, 200), 1)

        label = "DEMO MODE - SIMULATED"
        (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.putText(img, label, ((WIDTH - tw) // 2, HEIGHT - 16),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 160, 255), 1, cv2.LINE_AA)
        ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return base64.b64encode(buf).decode("utf-8") if ok else None

    def release(self) -> None:
        pass
