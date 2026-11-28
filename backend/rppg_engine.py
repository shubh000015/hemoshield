from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.signal import butter, filtfilt

FS = 30.0
WINDOW_S = 6.0
CALIBRATE_S = 4.0
BAND = (0.75, 3.0)
SNR_GATE = 4.0
COH_GATE = 0.60
WAVE_LEN = 120
NFFT = 1024
PEAK_HALF_WIDTH = 0.35
POS_WIN = int(1.6 * FS)
MOTION_GATE = 0.35
SAT_GATE = 0.15
DARK_LUMA = 40.0
VERDICT_HOLD_S = 1.0

_B, _A = butter(4, BAND, btype="bandpass", fs=FS)


def resample(ts: np.ndarray, rgb: np.ndarray) -> np.ndarray | None:
    ts, idx = np.unique(ts, return_index=True)
    rgb = rgb[idx]
    n = int((ts[-1] - ts[0]) * FS) + 1 if len(ts) > 1 else 0
    if n < 2 * POS_WIN:
        return None
    grid = ts[0] + np.arange(n) / FS
    return np.stack([np.interp(grid, ts, rgb[:, c]) for c in range(3)], 1)


def pos(rgb: np.ndarray) -> np.ndarray:
    """Wang et al. 2017 POS, overlap-added over 1.6 s windows."""
    win = sliding_window_view(rgb, POS_WIN, axis=0)
    cn = win / np.maximum(win.mean(2, keepdims=True), 1e-8) - 1.0
    r, g, b = cn[:, 0], cn[:, 1], cn[:, 2]
    s1, s2 = g - b, g + b - 2.0 * r
    h = s1 + (s1.std(1, keepdims=True) / (s2.std(1, keepdims=True) + 1e-8)) * s2
    h -= h.mean(1, keepdims=True)
    out = np.zeros(len(rgb))
    for k in range(POS_WIN):
        out[k:k + len(h)] += h[:, k]
    return out


def bandpass(x: np.ndarray) -> np.ndarray:
    return filtfilt(_B, _A, x) if len(x) > 3 * max(len(_A), len(_B)) else x - x.mean()


def spectrum(x: np.ndarray) -> tuple[float, float, dict]:
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)), max(NFFT, len(x)))) ** 2
    f = np.fft.rfftfreq(max(NFFT, len(x)), 1.0 / FS)
    band = (f >= BAND[0]) & (f <= BAND[1])
    f, p = f[band], p[band]
    i = int(np.argmax(p))
    noise = np.abs(f - f[i]) > PEAK_HALF_WIDTH
    snr = float(p[i] / (np.median(p[noise] if noise.any() else p) + 1e-12))
    bins = np.linspace(BAND[0], BAND[1], 48)
    coarse = np.interp(bins, f, p)
    return float(f[i] * 60.0), snr, {"hz": bins.round(3).tolist(), "power": (coarse / (coarse.max() + 1e-12)).round(4).tolist()}


def pearson(a: np.ndarray, b: np.ndarray) -> float:
    if a.std() < 1e-12 or b.std() < 1e-12:
        return 0.0
    r = float(np.corrcoef(a, b)[0, 1])
    return r if np.isfinite(r) else 0.0


@dataclass
class FlashChallenge:
    phase: str = "idle"
    started: float = 0.0
    samples: dict = field(default_factory=lambda: {"base": [], "cyan": [], "amber": []})
    result: dict | None = None
    SETTLE_S = 0.3

    def set_phase(self, phase: str, now: float) -> None:
        phase = phase.lower()
        if phase == "cyan":
            base = self.samples["base"][-15:]
            self.samples = {"base": base, "cyan": [], "amber": []}
            self.phase, self.started, self.result = "cyan", now, None
        elif phase == "amber" and self.phase == "cyan":
            self.phase, self.started = "amber", now
        elif phase == "end" and self.phase in ("cyan", "amber"):
            self.phase = "idle"
            self.result = self._score()

    def observe(self, t: float, left, right) -> None:
        if left is None or right is None:
            return
        rgb = (np.asarray(left) + np.asarray(right)) * 0.5
        if self.phase == "idle":
            self.samples["base"] = (self.samples["base"] + [rgb])[-30:]
        elif t - self.started >= self.SETTLE_S:
            self.samples[self.phase].append(rgb)

    def _score(self) -> dict:
        c, a = self.samples["cyan"], self.samples["amber"]
        if len(c) < 5 or len(a) < 5:
            return {"passed": False, "score": 0.0, "reason": "insufficient_samples"}
        c, a = np.mean(c, 0), np.mean(a, 0)
        delta = float(np.log((c[2] / c[0]) / (a[2] / a[0])) * 100.0)
        passed = delta > 1.5
        return {"passed": passed, "score": round(delta, 2), "reason": "chrominance_lock" if passed else "no_flash_reflectance"}

    def payload(self) -> dict:
        return {"phase": self.phase, "active": self.phase in ("cyan", "amber"), "result": self.result}


class RPPGEngine:
    def __init__(self):
        self.buf: deque = deque()
        self.challenge = FlashChallenge()
        self.status = "CALIBRATING"
        self.reason = "ACQUIRING"
        self._pending = (None, 0.0)
        self._bpm = 0.0
        self._last_face = 0.0
        self._last_t = None
        self.motion = 0.0

    def reset(self, reason: str = "ACQUIRING") -> None:
        self.buf.clear()
        self.status, self.reason = "CALIBRATING", reason
        self._pending = (None, 0.0)
        self._bpm = 0.0

    def push(self, t: float, rois) -> None:
        self.challenge.observe(t, rois.rgb[1], rois.rgb[2])
        dt = t - self._last_t if self._last_t is not None else 0.0
        self._last_t = t
        if 0 < dt < 0.5:
            self.motion = 0.7 * self.motion + 0.3 * rois.motion / dt
        if not rois.complete:
            self.motion = 0.0
            if t - self._last_face > 0.5 and self.buf:
                self.reset("NO_FACE")
            self.reason = "NO_FACE" if not rois.found else "ROI_OCCLUDED"
            return
        self._last_face = t
        if self.motion > MOTION_GATE:
            self.reset("HOLD_STILL")
            return
        if rois.saturation > SAT_GATE:
            self.reset("OVEREXPOSED")
            return
        self.buf.append((t, *rois.rgb, rois.luma))
        if len(self.buf) == 10 and self.reason in ("HOLD_STILL", "OVEREXPOSED", "NO_FACE", "ROI_OCCLUDED", "EXPOSURE_TUNING"):
            self.reason = "ACQUIRING"
        while self.buf and t - self.buf[0][0] > WINDOW_S:
            self.buf.popleft()

    def analyze(self) -> dict:
        elapsed = float(self.buf[-1][0] - self.buf[0][0]) if len(self.buf) > 1 else 0.0
        out = {
            "bpm": round(self._bpm, 1), "snr": 0.0, "coherence": 0.0, "pairs": [0.0, 0.0, 0.0],
            "status": "CALIBRATING", "reason": self.reason, "waveform": [], "fft_bins": {"hz": [], "power": []},
            "elapsed": round(elapsed, 2), "samples": len(self.buf), "challenge": self.challenge.payload(),
        }
        if elapsed < 2.0:
            self.status = "CALIBRATING"
            return out
        ts = np.fromiter((s[0] for s in self.buf), float, len(self.buf))
        traces = []
        for k in (1, 2, 3):
            rgb = resample(ts, np.stack([s[k] for s in self.buf]))
            if rgb is None:
                return out
            traces.append(bandpass(pos(rgb)))
        n = min(map(len, traces))
        fh, lc, rc = (x[-n:] for x in traces)
        pairs = [pearson(fh, lc), pearson(fh, rc), pearson(lc, rc)]
        coherence = float(np.mean(sorted(pairs)[1:]))
        fused = np.mean([x / (x.std() + 1e-12) for x in (fh, lc, rc)], 0)
        bpm, snr, bins = spectrum(fused)
        self._bpm = bpm if self._bpm <= 0 else 0.3 * bpm + 0.7 * self._bpm
        luma = float(np.mean([s[4] for s in self.buf]))

        if elapsed < CALIBRATE_S:
            verdict, reason = "CALIBRATING", "LOCKING"
        elif snr > SNR_GATE and coherence > COH_GATE:
            verdict, reason = "VERIFIED_HUMAN", "PULSE_COHERENT"
        else:
            verdict = "SYNTHETIC_NO_PULSE"
            reason = "LOW_LIGHT" if luma < DARK_LUMA else ("INCOHERENT" if snr > SNR_GATE else "NO_PERIODICITY")
        self._commit(verdict, ts[-1])
        self.reason = reason
        wave = fused[-WAVE_LEN:]
        out.update({
            "bpm": round(self._bpm, 1), "snr": round(snr, 2), "coherence": round(coherence, 3),
            "pairs": [round(p, 3) for p in pairs], "status": self.status, "reason": reason,
            "waveform": (wave / (np.abs(wave).max() + 1e-12)).round(4).tolist(), "fft_bins": bins,
        })
        return out

    def _commit(self, verdict: str, t: float) -> None:
        if verdict == "CALIBRATING":
            self.status, self._pending = verdict, (None, 0.0)
            return
        if verdict == self.status:
            self._pending = (None, 0.0)
        elif self._pending[0] != verdict:
            self._pending = (verdict, t)
        elif t - self._pending[1] >= VERDICT_HOLD_S:
            self.status, self._pending = verdict, (None, 0.0)
