from __future__ import annotations

import threading
import time
import urllib.request
from collections import deque
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from scipy.signal import butter, filtfilt
from scipy.sparse import spdiags

WEIGHTS = Path(__file__).resolve().parent / "models" / "MA-UBFC_efficientphys.pth"
WEIGHTS_URL = "https://raw.githubusercontent.com/ubicomplab/rPPG-Toolbox/main/final_model_release/MA-UBFC_efficientphys.pth"
IMG = 72
DEPTH = 10
FS = 30.0
CHUNK = 180
PERIOD_S = 1.0


class _TSM(nn.Module):
    def __init__(self, n_segment=10, fold_div=3):
        super().__init__()
        self.n_segment, self.fold_div = n_segment, fold_div

    def forward(self, x):
        nt, c, h, w = x.size()
        x = x.view(nt // self.n_segment, self.n_segment, c, h, w)
        fold = c // self.fold_div
        out = torch.zeros_like(x)
        out[:, :-1, :fold] = x[:, 1:, :fold]
        out[:, 1:, fold:2 * fold] = x[:, :-1, fold:2 * fold]
        out[:, :, 2 * fold:] = x[:, :, 2 * fold:]
        return out.view(nt, c, h, w)


class _AttnMask(nn.Module):
    def forward(self, x):
        s = x.sum(dim=(2, 3), keepdim=True)
        return x / s * x.shape[2] * x.shape[3] * 0.5


class EfficientPhys(nn.Module):
    """Liu et al., WACV 2023; layer names match rPPG-Toolbox checkpoints."""

    def __init__(self, frame_depth=DEPTH, img_size=IMG):
        super().__init__()
        self.TSM_1, self.TSM_2, self.TSM_3, self.TSM_4 = (_TSM(frame_depth) for _ in range(4))
        self.motion_conv1 = nn.Conv2d(3, 32, 3, padding=1)
        self.motion_conv2 = nn.Conv2d(32, 32, 3)
        self.motion_conv3 = nn.Conv2d(32, 64, 3, padding=1)
        self.motion_conv4 = nn.Conv2d(64, 64, 3)
        self.apperance_att_conv1 = nn.Conv2d(32, 1, 1)
        self.attn_mask_1 = _AttnMask()
        self.apperance_att_conv2 = nn.Conv2d(64, 1, 1)
        self.attn_mask_2 = _AttnMask()
        self.avg_pooling_1 = nn.AvgPool2d(2)
        self.avg_pooling_3 = nn.AvgPool2d(2)
        self.final_dense_1 = nn.Linear({36: 3136, 72: 16384, 96: 30976}[img_size], 128)
        self.final_dense_2 = nn.Linear(128, 1)
        self.batch_norm = nn.BatchNorm2d(3)

    def forward(self, x):
        x = self.batch_norm(torch.diff(x, dim=0))
        d = torch.tanh(self.motion_conv1(self.TSM_1(x)))
        d = torch.tanh(self.motion_conv2(self.TSM_2(d)))
        d = self.avg_pooling_1(d * self.attn_mask_1(torch.sigmoid(self.apperance_att_conv1(d))))
        d = torch.tanh(self.motion_conv3(self.TSM_3(d)))
        d = torch.tanh(self.motion_conv4(self.TSM_4(d)))
        d = self.avg_pooling_3(d * self.attn_mask_2(torch.sigmoid(self.apperance_att_conv2(d))))
        return self.final_dense_2(torch.tanh(self.final_dense_1(d.flatten(1))))


def _detrend(x: np.ndarray, lam: float = 100.0) -> np.ndarray:
    n = len(x)
    ones = np.ones(n)
    d = spdiags(np.array([ones, -2 * ones, ones]), np.array([0, 1, 2]), n - 2, n).toarray()
    return (np.eye(n) - np.linalg.inv(np.eye(n) + lam ** 2 * d.T @ d)) @ x


class NeuralRPPG:
    def __init__(self, weights: Path = WEIGHTS):
        if not weights.exists():
            weights.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(WEIGHTS_URL, str(weights))
        torch.set_num_threads(2)
        self.model = EfficientPhys()
        state = torch.load(str(weights), map_location="cpu", weights_only=True)
        self.model.load_state_dict({k.removeprefix("module."): v for k, v in state.items()})
        self.model.eval()
        self._b, self._a = butter(1, (0.6, 3.3), btype="bandpass", fs=FS)

    @torch.no_grad()
    def infer(self, crops: np.ndarray) -> np.ndarray:
        n = (len(crops) - 1) // DEPTH * DEPTH
        x = crops[-(n + 1):].astype(np.float32)
        x = (x - x.mean()) / (x.std() + 1e-6)
        out = self.model(torch.from_numpy(x).permute(0, 3, 1, 2)).squeeze(1).numpy()
        return filtfilt(self._b, self._a, _detrend(np.cumsum(out)))


_shared: NeuralRPPG | None = None
_shared_lock = threading.Lock()


def shared_model() -> NeuralRPPG | None:
    global _shared
    with _shared_lock:
        if _shared is None:
            try:
                _shared = NeuralRPPG()
            except Exception:
                return None
        return _shared


class NeuralWorker:
    """Runs EfficientPhys on the trailing 6 s of 72x72 face crops once per second, off the capture thread."""

    def __init__(self, spectrum_fn):
        self._spectrum = spectrum_fn
        self._buf: deque = deque()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self.result = {"available": False, "bpm": 0.0, "snr": 0.0, "latency_ms": 0}
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def push(self, t: float, crop) -> None:
        with self._lock:
            if crop is None:
                self._buf.clear()
                return
            self._buf.append((t, crop))
            while self._buf and t - self._buf[0][0] > CHUNK / FS + 1.0:
                self._buf.popleft()

    def reset(self) -> None:
        with self._lock:
            self._buf.clear()
        self.result = {**self.result, "bpm": 0.0, "snr": 0.0}

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        model = shared_model()
        self.result = {**self.result, "available": model is not None}
        while model is not None and not self._stop.wait(PERIOD_S):
            with self._lock:
                if len(self._buf) < 2 or self._buf[-1][0] - self._buf[0][0] < CHUNK / FS:
                    continue
                ts = np.array([b[0] for b in self._buf])
                frames = [b[1] for b in self._buf]
            grid = ts[-1] - np.arange(CHUNK + 1)[::-1] / FS
            idx = np.clip(np.searchsorted(ts, grid), 0, len(ts) - 1)
            t0 = time.perf_counter()
            try:
                with _shared_lock:
                    wave = model.infer(np.stack([frames[i] for i in idx]))
            except Exception:
                continue
            bpm, snr, _ = self._spectrum(wave)
            self.result = {"available": True, "bpm": round(bpm, 1), "snr": round(snr, 2),
                           "latency_ms": int((time.perf_counter() - t0) * 1000)}
