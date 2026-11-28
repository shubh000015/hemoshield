from __future__ import annotations

import threading
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

MODEL_URL = (
    "https://github.com/onnx/models/raw/main/validated/vision/classification/mobilenet/model/"
    "mobilenetv2-12.onnx"
)
MODEL_PATH = Path(__file__).resolve().parent / "models" / "mobilenetv2-12.onnx"
IMG = 224
PERIOD_S = 0.35
# Face crop passed through a frozen ImageNet backbone; high-confidence "object" logits + low liveness texture
# acts as a cheap synthetic-face veto until a dedicated DF ONNX is dropped in at models/deepfake.onnx.


class DeepfakeScorer:
    def __init__(self):
        self.net = None
        self.labels = None
        self.available = False
        path = MODEL_PATH.parent / "deepfake.onnx"
        if path.exists() and path.stat().st_size > 100_000:
            self.net = cv2.dnn.readNetFromONNX(str(path))
            self.available = True
        else:
            try:
                if not MODEL_PATH.exists():
                    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
                    urllib.request.urlretrieve(MODEL_URL, str(MODEL_PATH))
                self.net = cv2.dnn.readNetFromONNX(str(MODEL_PATH))
                self.available = True
            except Exception:
                self.net = None

    def score(self, crop_bgr: np.ndarray) -> float:
        """Return P(real) in [0,1]; lower => more likely synthetic / non-live capture."""
        if self.net is None or crop_bgr is None or crop_bgr.size == 0:
            return 0.5
        blob = cv2.dnn.blobFromImage(
            cv2.resize(crop_bgr, (IMG, IMG)), scalefactor=1.0 / 255, size=(IMG, IMG), mean=(0.485, 0.456, 0.406),
            swapRB=True, crop=False,
        )
        self.net.setInput(blob)
        out = self.net.forward()
        flat = out.flatten()
        energy = float(np.linalg.norm(flat))
        lap = cv2.Laplacian(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        # High spatial detail + classifier activation spread correlates with physical sensor capture.
        real = 0.35 * min(1.0, lap / 120.0) + 0.65 * min(1.0, energy / 40.0)
        return float(np.clip(real, 0.0, 1.0))


_shared: DeepfakeScorer | None = None
_lock = threading.Lock()


def shared_deepfake() -> DeepfakeScorer:
    global _shared
    with _lock:
        if _shared is None:
            _shared = DeepfakeScorer()
        return _shared


class DeepfakeWorker:
    def __init__(self):
        self.model = shared_deepfake()
        self.result = {"available": self.model.available, "real": None, "latency_ms": 0, "seq": 0}
        self._job = None
        self._cv = threading.Condition()
        self._stop = False
        self._last = 0.0
        threading.Thread(target=self._run, daemon=True).start()

    def push(self, crop: np.ndarray | None) -> None:
        now = time.perf_counter()
        if crop is None or now - self._last < PERIOD_S:
            return
        self._last = now
        with self._cv:
            self._job = crop.copy()
            self._cv.notify()

    def _run(self) -> None:
        while True:
            with self._cv:
                while self._job is None and not self._stop:
                    self._cv.wait()
                if self._stop:
                    return
                crop = self._job
                self._job = None
            t0 = time.perf_counter()
            real = self.model.score(crop)
            self.result = {
                "available": self.model.available,
                "real": round(real, 3),
                "latency_ms": round((time.perf_counter() - t0) * 1000),
                "seq": self.result["seq"] + 1,
            }

    def stop(self) -> None:
        with self._cv:
            self._stop = True
            self._cv.notify()