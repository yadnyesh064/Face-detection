"""Head pose estimation from MediaPipe face landmarks.

Six stable landmarks are matched against a generic 3D face model with
OpenCV's solvePnP. The result is an approximation: the 3D model is not
fitted to the individual and the camera intrinsics are guessed, so treat
angles as indicative (a few degrees of error is normal), not measured.

Coordinate convention (OpenCV camera frame): x right, y down, z away
from the camera. Angles are returned in degrees:

* pitch - rotation about x (positive: nose moves down)
* yaw   - rotation about y (positive: nose moves toward image right)
* roll  - rotation about z (positive: clockwise in the image)
"""

from __future__ import annotations

import cv2
import numpy as np

# MediaPipe Face Mesh landmark indexes (subject's right eye is image-left
# in an unmirrored frame).
LANDMARK_IDS = {
    "nose_tip": 1,
    "chin": 152,
    "right_eye_outer": 33,
    "left_eye_outer": 263,
    "mouth_right": 61,
    "mouth_left": 291,
}

# Generic face model, roughly millimetres, nose tip at the origin.
MODEL_POINTS = np.array(
    [
        (0.0, 0.0, 0.0),  # nose tip
        (0.0, 66.0, 13.0),  # chin
        (-45.0, -34.0, 27.0),  # right eye outer corner
        (45.0, -34.0, 27.0),  # left eye outer corner
        (-30.0, 30.0, 25.0),  # mouth right corner
        (30.0, 30.0, 25.0),  # mouth left corner
    ],
    dtype=np.float64,
)

_ORDER = [
    "nose_tip",
    "chin",
    "right_eye_outer",
    "left_eye_outer",
    "mouth_right",
    "mouth_left",
]


def rotation_from_euler(pitch: float, yaw: float, roll: float) -> np.ndarray:
    """Build R = Rz(roll) @ Ry(yaw) @ Rx(pitch) from angles in degrees."""
    p, y, r = np.radians([pitch, yaw, roll])
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    return rz @ ry @ rx


def euler_from_rotation(rot: np.ndarray) -> tuple[float, float, float]:
    """Inverse of :func:`rotation_from_euler`. Returns (pitch, yaw, roll) in degrees."""
    yaw = np.arcsin(np.clip(-rot[2, 0], -1.0, 1.0))
    if abs(np.cos(yaw)) > 1e-6:
        pitch = np.arctan2(rot[2, 1], rot[2, 2])
        roll = np.arctan2(rot[1, 0], rot[0, 0])
    else:  # gimbal lock
        pitch = np.arctan2(-rot[1, 2], rot[1, 1])
        roll = 0.0
    return tuple(float(v) for v in np.degrees([pitch, yaw, roll]))


def camera_matrix(width: int, height: int) -> np.ndarray:
    """Pinhole camera guess: focal length ~ image width, centre at the middle."""
    focal = float(width)
    return np.array(
        [[focal, 0, width / 2.0], [0, focal, height / 2.0], [0, 0, 1]], dtype=np.float64
    )


def estimate_head_pose(landmarks, width: int, height: int) -> dict[str, float] | None:
    """Estimate head pose from normalised landmarks.

    ``landmarks`` is a sequence of objects (or dicts) with ``x`` and ``y``
    in the 0..1 range, indexed like the MediaPipe face mesh. Returns
    ``{"pitch", "yaw", "roll"}`` in degrees, or ``None`` if the estimate
    could not be computed.
    """
    try:
        image_points = np.array(
            [
                (_get(landmarks[LANDMARK_IDS[name]], "x") * width,
                 _get(landmarks[LANDMARK_IDS[name]], "y") * height)
                for name in _ORDER
            ],
            dtype=np.float64,
        )
    except (IndexError, KeyError, TypeError):
        return None

    ok, rvec, _tvec = cv2.solvePnP(
        MODEL_POINTS,
        image_points,
        camera_matrix(width, height),
        np.zeros((4, 1)),
        flags=cv2.SOLVEPNP_ITERATIVE,
    )
    if not ok:
        return None

    rot, _ = cv2.Rodrigues(rvec)
    pitch, yaw, roll = euler_from_rotation(rot)
    return {
        "pitch": round(pitch, 1),
        "yaw": round(yaw, 1),
        "roll": round(roll, 1),
    }


def _get(point, key: str) -> float:
    return point[key] if isinstance(point, dict) else getattr(point, key)
