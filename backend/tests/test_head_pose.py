import itertools
import os
import sys

import cv2
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from head_pose import (  # noqa: E402
    LANDMARK_IDS,
    MODEL_POINTS,
    _ORDER,
    camera_matrix,
    estimate_head_pose,
    euler_from_rotation,
    rotation_from_euler,
)

W, H = 640, 480


def synthetic_landmarks(pitch, yaw, roll, distance=600.0):
    """Project the generic model at a known pose into a 478-entry landmark list."""
    rot = rotation_from_euler(pitch, yaw, roll)
    rvec, _ = cv2.Rodrigues(rot)
    tvec = np.array([[0.0], [0.0], [distance]])
    pts, _ = cv2.projectPoints(MODEL_POINTS, rvec, tvec, camera_matrix(W, H), np.zeros((4, 1)))
    landmarks = [{"x": 0.5, "y": 0.5, "z": 0.0} for _ in range(478)]
    for name, (px, py) in zip(_ORDER, pts.reshape(-1, 2)):
        landmarks[LANDMARK_IDS[name]] = {"x": px / W, "y": py / H, "z": 0.0}
    return landmarks


def test_euler_round_trip():
    for pitch, yaw, roll in itertools.product([-30, 0, 25], [-40, 0, 35], [-20, 0, 15]):
        got = euler_from_rotation(rotation_from_euler(pitch, yaw, roll))
        assert got == pytest.approx((pitch, yaw, roll), abs=1e-6)


def test_frontal_face_is_near_zero():
    pose = estimate_head_pose(synthetic_landmarks(0, 0, 0), W, H)
    assert pose is not None
    assert all(abs(v) < 1.0 for v in pose.values())


@pytest.mark.parametrize(
    "pitch,yaw,roll",
    [(0, 25, 0), (0, -25, 0), (15, 0, 0), (-15, 0, 0), (0, 0, 20), (0, 0, -20), (10, 20, -10)],
)
def test_recovers_known_pose(pitch, yaw, roll):
    pose = estimate_head_pose(synthetic_landmarks(pitch, yaw, roll), W, H)
    assert pose is not None
    assert pose["pitch"] == pytest.approx(pitch, abs=3.0)
    assert pose["yaw"] == pytest.approx(yaw, abs=3.0)
    assert pose["roll"] == pytest.approx(roll, abs=3.0)


def test_bad_input_returns_none():
    assert estimate_head_pose([], W, H) is None
