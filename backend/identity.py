from __future__ import annotations

import numpy as np


def _embed(crop: np.ndarray) -> np.ndarray | None:
    if crop is None or crop.size == 0:
        return None
    small = crop[:, :, ::-1].astype(np.float32)
    small = small / 255.0
    small = (small - small.mean()) / (small.std() + 1e-6)
    return small.flatten()


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8))


class IdentityLock:
    DRIFT_THRESH = 0.82

    def __init__(self):
        self.reference: np.ndarray | None = None
        self.drift = 0.0
        self.enrolled = False

    def reset(self) -> None:
        self.reference = None
        self.drift = 0.0
        self.enrolled = False

    def enroll(self, crop: np.ndarray) -> bool:
        emb = _embed(crop)
        if emb is None:
            return False
        self.reference, self.enrolled = emb, True
        self.drift = 1.0
        return True

    def check(self, crop: np.ndarray) -> dict:
        if not self.enrolled or self.reference is None:
            return {"enrolled": False, "drift": None, "ok": True}
        emb = _embed(crop)
        if emb is None:
            return {"enrolled": True, "drift": None, "ok": False}
        self.drift = cosine(self.reference, emb)
        return {"enrolled": True, "drift": round(self.drift, 3), "ok": self.drift >= self.DRIFT_THRESH}