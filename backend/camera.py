from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np

# Ordered dark -> bright. DirectShow exposure is log2 seconds; -4 caps webcams near 15 fps, the floor for rPPG.
LADDER = [(-7, 64), (-6, 64), (-6, 96), (-6, 128), (-5, 96), (-5, 128), (-4, 96), (-4, 128)]
START = 4
RED_HI, RED_LO, SAT_HI = 215.0, 105.0, 0.03
SETTLE_S = 0.8


class LiveCamera:
    is_live = True

    def __init__(self, index: int = 0):
        api = cv2.CAP_DSHOW if sys.platform == "win32" else cv2.CAP_ANY
        self.cap = cv2.VideoCapture(index, api)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(index)
        for prop, val in ((cv2.CAP_PROP_FRAME_WIDTH, 640), (cv2.CAP_PROP_FRAME_HEIGHT, 480),
                          (cv2.CAP_PROP_FPS, 30), (cv2.CAP_PROP_BUFFERSIZE, 1)):
            self.cap.set(prop, val)
        self.level = START
        self.locked = False
        self._changed = 0.0
        self._frames = []
        self.manual = self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
        self.cap.set(cv2.CAP_PROP_AUTO_WB, 0)
        self._apply()

    def opened(self) -> bool:
        return self.cap.isOpened()

    def read(self):
        ok, frame = self.cap.read()
        t = time.perf_counter()
        if ok:
            self._frames = (self._frames + [t])[-30:]
        return ok, frame, t

    @property
    def fps(self) -> float:
        f = self._frames
        return (len(f) - 1) / (f[-1] - f[0]) if len(f) > 2 and f[-1] > f[0] else 0.0

    def _apply(self) -> None:
        e, g = LADDER[self.level]
        self.cap.set(cv2.CAP_PROP_EXPOSURE, e)
        self.cap.set(cv2.CAP_PROP_GAIN, g)
        self._changed = time.perf_counter()

    def tune(self, rois, frame: np.ndarray) -> bool:
        """Face-aware exposure: keep skin red channel unclipped yet bright, then hold steady for rPPG."""
        if not self.manual or time.perf_counter() - self._changed < SETTLE_S:
            return False
        if rois.found and rois.red > 0:
            bright, dark = rois.saturation > SAT_HI or rois.red > RED_HI, rois.red < RED_LO
            if self.locked:
                bright, dark = rois.saturation > 0.10 or rois.red > 238, rois.red < 70
        else:
            m = float(frame[::8, ::8].mean())
            bright, dark = m > 170, m < 60
        step = -1 if bright else (1 if dark else 0)
        nxt = int(np.clip(self.level + step, 0, len(LADDER) - 1))
        if nxt == self.level:
            self.locked = self.locked or (rois.found and step == 0)
            return False
        self.level, self.locked = nxt, False
        self._apply()
        return True

    def info(self) -> dict:
        e, g = LADDER[self.level]
        return {"exposure": e, "gain": g, "locked": self.locked, "fps": round(self.fps, 1)}

    def release(self) -> None:
        self.cap.release()


class VideoFile:
    is_live = False

    def __init__(self, path: Path):
        self.cap = cv2.VideoCapture(str(path))
        native = self.cap.get(cv2.CAP_PROP_FPS)
        self.native_fps = native if 1 < native < 240 else 30.0
        self._i = 0
        self._loop = 0
        self._t0 = time.perf_counter()

    def opened(self) -> bool:
        return self.cap.isOpened()

    def read(self):
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self._loop += 1
            self._i = 0
            self._t0 = time.perf_counter()
            return False, None, 0.0
        t = self._i / self.native_fps
        self._i += 1
        lag = self._t0 + t - time.perf_counter()
        if lag > 0:
            time.sleep(lag)
        return True, frame, t + self._loop * 1e4

    @property
    def fps(self) -> float:
        return self.native_fps

    def tune(self, rois, frame) -> bool:
        return False

    def info(self) -> dict:
        return {"exposure": None, "gain": None, "locked": True, "fps": round(self.native_fps, 1)}

    def release(self) -> None:
        self.cap.release()
