"""Video-call frame guard: face PAD (MiniFASNet) + synthetic-face heuristic (ONNX)."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from antispoof import shared_antispoof
from deepfake import shared_deepfake

_cascade = None


def _face_cascade():
    global _cascade
    if _cascade is None:
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _cascade = cv2.CascadeClassifier(path)
    return _cascade


def _largest_face(gray: np.ndarray) -> tuple[int, int, int, int] | None:
    cas = _face_cascade()
    if cas.empty():
        return None
    faces = cas.detectMultiScale(gray, scaleFactor=1.08, minNeighbors=4, minSize=(48, 48))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
    return int(x), int(y), int(w), int(h)


def analyze_call_frame(image_bytes: bytes) -> dict[str, Any]:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        return {"module": "call_guard", "status": "ERROR", "error": "invalid_image"}

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    face = _largest_face(gray)
    if not face:
        return {
            "module": "call_guard",
            "status": "NO_FACE",
            "advice": "No face detected in frame.",
            "synthetic_risk": None,
        }

    x, y, w, h = face
    crop = frame[y : y + h, x : x + w]
    pad = shared_antispoof()
    df = shared_deepfake()

    live_p = pad.score(frame, face) if pad else 0.5
    real_p = df.score(crop) if df else 0.5

    synthetic_risk = float(1.0 - 0.55 * live_p - 0.45 * real_p)
    synthetic_risk = max(0.0, min(0.98, synthetic_risk))

    if synthetic_risk >= 0.62:
        status = "SYNTHETIC_LIKELY"
        advice = "Participant may be a spoofed or deepfake video — verify identity another way."
    elif synthetic_risk >= 0.45:
        status = "UNCERTAIN"
        advice = "Weak liveness signal on call video — watch for lip-sync issues or frozen regions."
    else:
        status = "LIVE_LIKELY"
        advice = "Face passes PAD/deepfake heuristics on this sample."

    return {
        "module": "call_guard",
        "status": status,
        "synthetic_risk": round(synthetic_risk, 3),
        "pad_live_probability": round(live_p, 3),
        "deepfake_real_probability": round(real_p, 3),
        "face_box": {"x": x, "y": y, "w": w, "h": h},
        "advice": advice,
    }