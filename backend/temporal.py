from __future__ import annotations

import cv2
import numpy as np


class DuplicateFrameDetector:
    """Detects frozen / looped video on file playback via cheap frame fingerprint drift."""

    def __init__(self, window: int = 45):
        self.window = window
        self._fp: list[float] = []
        self._last_small = None
        self.score = 0.0

    def reset(self) -> None:
        self._fp.clear()
        self._last_small = None
        self.score = 0.0

    def push(self, frame: np.ndarray) -> None:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (48, 48), interpolation=cv2.INTER_AREA)
        if self._last_small is not None:
            d = float(np.mean(np.abs(small.astype(np.float32) - self._last_small)))
            self._fp.append(d)
            if len(self._fp) > self.window:
                self._fp.pop(0)
            if len(self._fp) >= 20:
                med = float(np.median(self._fp))
                self.score = float(np.mean(np.array(self._fp) < max(1.5, med * 0.15)))
        self._last_small = small.astype(np.float32)

    def frozen(self, thresh: float = 0.65) -> bool:
        return len(self._fp) >= 20 and self.score >= thresh