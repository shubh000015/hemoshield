from __future__ import annotations

import threading
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

REPO = "https://raw.githubusercontent.com/minivision-ai/Silent-Face-Anti-Spoofing/master/resources/anti_spoof_models/"
MODELS = Path(__file__).resolve().parent / "models"
# (file, crop scale, SE variant); ensemble of the two released Minivision MiniFASNet checkpoints, 80x80 BGR in [0,255]
SPECS = (
    ("2.7_80x80_MiniFASNetV2.pth", 2.7, False),
    ("4_0_0_80x80_MiniFASNetV1SE.pth", 4.0, True),
    ("2.7_80x80_MiniFASNetV2SE.pth", 2.7, True),
)
KEEP_V1 = [32, 32, 103, 103, 64, 13, 13, 64, 26, 26, 64, 13, 13, 64, 52, 52, 64, 231, 231, 128, 154, 154, 128, 52, 52,
           128, 26, 26, 128, 52, 52, 128, 26, 26, 128, 26, 26, 128, 308, 308, 128, 26, 26, 128, 26, 26, 128, 512, 512]
KEEP_V2 = [32, 32, 103, 103, 64, 13, 13, 64, 13, 13, 64, 13, 13, 64, 13, 13, 64, 231, 231, 128, 231, 231, 128, 52, 52,
           128, 26, 26, 128, 77, 77, 128, 26, 26, 128, 26, 26, 128, 308, 308, 128, 26, 26, 128, 26, 26, 128, 512, 512]
REAL = 1
PERIOD_S = 0.2


class ConvBlock(nn.Module):
    def __init__(self, i, o, k=1, s=1, p=0, g=1, act=True):
        super().__init__()
        self.conv = nn.Conv2d(i, o, k, s, p, groups=g, bias=False)
        self.bn = nn.BatchNorm2d(o)
        if act:
            self.prelu = nn.PReLU(o)

    def forward(self, x):
        x = self.bn(self.conv(x))
        return self.prelu(x) if hasattr(self, "prelu") else x


class SEModule(nn.Module):
    def __init__(self, c, r):
        super().__init__()
        self.fc1, self.bn1 = nn.Conv2d(c, c // r, 1, bias=False), nn.BatchNorm2d(c // r)
        self.fc2, self.bn2 = nn.Conv2d(c // r, c, 1, bias=False), nn.BatchNorm2d(c)

    def forward(self, x):
        w = F.relu(self.bn1(self.fc1(F.adaptive_avg_pool2d(x, 1))))
        return x * torch.sigmoid(self.bn2(self.fc2(w)))


class DepthWise(nn.Module):
    def __init__(self, c1, c2, c3, residual=False, stride=2, se=0):
        super().__init__()
        self.conv = ConvBlock(c1[0], c1[1])
        self.conv_dw = ConvBlock(c2[0], c2[1], 3, stride, 1, g=c2[0])
        self.project = ConvBlock(c3[0], c3[1], act=False)
        self.residual = residual
        if se:
            self.se_module = SEModule(c3[1], se)

    def forward(self, x):
        y = self.project(self.conv_dw(self.conv(x)))
        if not self.residual:
            return y
        return x + (self.se_module(y) if hasattr(self, "se_module") else y)


class Residual(nn.Module):
    def __init__(self, k, idx, se):
        super().__init__()
        self.model = nn.Sequential(*[
            DepthWise((k[a], k[a + 1]), (k[a + 1], k[a + 2]), (k[a + 2], k[a + 3]), True, 1, 4 if se and n == len(idx) - 1 else 0)
            for n, a in enumerate(idx)])

    def forward(self, x):
        return self.model(x)


class MiniFASNet(nn.Module):
    def __init__(self, k, se=False, classes=3):
        super().__init__()
        self.conv1 = ConvBlock(3, k[0], 3, 2, 1)
        self.conv2_dw = ConvBlock(k[0], k[1], 3, 1, 1, g=k[1])
        self.conv_23 = DepthWise((k[1], k[2]), (k[2], k[3]), (k[3], k[4]))
        self.conv_3 = Residual(k, (4, 7, 10, 13), se)
        self.conv_34 = DepthWise((k[16], k[17]), (k[17], k[18]), (k[18], k[19]))
        self.conv_4 = Residual(k, (19, 22, 25, 28, 31, 34), se)
        self.conv_45 = DepthWise((k[37], k[38]), (k[38], k[39]), (k[39], k[40]))
        self.conv_5 = Residual(k, (40, 43), se)
        self.conv_6_sep = ConvBlock(k[46], k[47])
        self.conv_6_dw = ConvBlock(k[47], k[48], 5, g=k[48], act=False)
        self.linear = nn.Linear(512, 128, bias=False)
        self.bn = nn.BatchNorm1d(128)
        self.prob = nn.Linear(128, classes, bias=False)

    def forward(self, x):
        for m in (self.conv1, self.conv2_dw, self.conv_23, self.conv_3, self.conv_34, self.conv_4, self.conv_45,
                  self.conv_5, self.conv_6_sep, self.conv_6_dw):
            x = m(x)
        return self.prob(self.bn(self.linear(x.flatten(1))))


def _crop(frame: np.ndarray, face, scale: float) -> np.ndarray:
    h, w = frame.shape[:2]
    x, y, bw, bh = face
    scale = min((h - 1) / bh, (w - 1) / bw, scale)
    nw, nh = bw * scale, bh * scale
    cx, cy = x + bw / 2, y + bh / 2
    x0, y0 = cx - nw / 2, cy - nh / 2
    x0, y0 = min(max(0, x0), w - 1 - nw), min(max(0, y0), h - 1 - nh)
    x0, y0 = int(max(0, x0)), int(max(0, y0))
    return cv2.resize(frame[y0:int(y0 + nh) + 1, x0:int(x0 + nw) + 1], (80, 80))


class AntiSpoof:
    def __init__(self):
        self.nets = []
        for name, scale, se in SPECS:
            path = MODELS / name
            try:
                if not path.exists() or path.stat().st_size < 1_000_000:
                    MODELS.mkdir(parents=True, exist_ok=True)
                    urllib.request.urlretrieve(REPO + name, str(path))
                keep = KEEP_V1 if "V1" in name else KEEP_V2
                classes = 4 if "V2SE" in name else 3
                net = MiniFASNet(keep, se, classes=classes)
                sd = torch.load(path, map_location="cpu", weights_only=True)
                net.load_state_dict({k.removeprefix("module."): v for k, v in sd.items()})
                self.nets.append((net.eval(), scale))
            except Exception:
                continue

    @torch.no_grad()
    def score(self, frame: np.ndarray, face) -> float:
        probs = []
        for net, scale in self.nets:
            x = torch.from_numpy(_crop(frame, face, scale).transpose(2, 0, 1).copy()).float()[None]
            p = F.softmax(net(x), 1)[0].numpy()
            probs.append(float(p[REAL]))
        return float(np.median(probs))


_shared: AntiSpoof | None = None
_lock = threading.Lock()


def shared_antispoof() -> AntiSpoof | None:
    global _shared
    with _lock:
        if _shared is None:
            try:
                _shared = AntiSpoof()
            except Exception:
                return None
        return _shared


class SpoofWorker:
    def __init__(self):
        self.model = shared_antispoof()
        self.result = {"available": self.model is not None, "live": None, "latency_ms": 0, "seq": 0}
        self._job = None
        self._cv = threading.Condition()
        self._stop = False
        self._last = 0.0
        if self.model is not None:
            threading.Thread(target=self._run, daemon=True).start()

    def push(self, frame: np.ndarray, face) -> None:
        now = time.perf_counter()
        if self.model is None or face is None or now - self._last < PERIOD_S:
            return
        self._last = now
        with self._cv:
            self._job = (frame.copy(), face)
            self._cv.notify()

    def _run(self) -> None:
        while True:
            with self._cv:
                while self._job is None and not self._stop:
                    self._cv.wait()
                if self._stop:
                    return
                frame, face = self._job
                self._job = None
            t0 = time.perf_counter()
            live = self.model.score(frame, face)
            self.result = {"available": True, "live": live, "latency_ms": round((time.perf_counter() - t0) * 1000),
                           "seq": self.result["seq"] + 1}

    def stop(self) -> None:
        with self._cv:
            self._stop = True
            self._cv.notify()
