from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

try:
    import librosa
except ImportError:
    librosa = None

from mfcc_gnb_xtractnet import ensure_bundle, load_bundle, predict_xtractnet

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".opus", ".mpeg", ".mpga"}


@dataclass
class VoiceVerdict:
    status: str  # AUTHENTIC | SYNTHETIC | INCONCLUSIVE
    confidence: float
    synthetic_score: float
    signals: dict[str, Any]
    notes: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "confidence": round(self.confidence, 3),
            "synthetic_score": round(self.synthetic_score, 3),
            "human_score": round(1.0 - self.synthetic_score, 3),
            "signals": self.signals,
            "notes": self.notes,
            "engine": "MFCC-GNB-XtractNet",
        }


def _load_audio(path: Path, target_sr: int = 16_000) -> tuple[np.ndarray, int]:
    if librosa is None:
        raise RuntimeError("librosa_not_installed")
    y, sr = librosa.load(str(path), sr=target_sr, mono=True)
    if y.size < int(0.35 * sr):
        raise ValueError("audio_too_short")
    peak = np.max(np.abs(y))
    if peak > 1e-6:
        y = y / peak
    return y.astype(np.float32), sr


def _heuristic_overlay(y: np.ndarray, sr: int) -> tuple[float, dict[str, float]]:
    """Lightweight prosody cues blended with XtractNet (does not replace the model)."""
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    d_mfcc = librosa.feature.delta(mfcc)
    hist, _ = np.histogram(d_mfcc.flatten(), bins=32, density=True)
    hist = hist[hist > 0]
    mfcc_entropy = float(-np.sum(hist * np.log(hist))) if hist.size else 0.0
    flatness = float(np.mean(librosa.feature.spectral_flatness(y=y)))
    f0, voiced_flag, _ = librosa.pyin(y, fmin=60, fmax=400, sr=sr)
    voiced = f0[voiced_flag] if voiced_flag is not None else np.array([], dtype=float)
    voiced = voiced[np.isfinite(voiced)]
    jitter = float(np.median(np.abs(np.diff(voiced))) / (np.median(voiced) + 1e-9)) if voiced.size > 8 else 0.1

    score = 0.0
    score += float(np.clip((0.42 - flatness) * 1.0, 0, 0.12))
    score += float(np.clip((0.1 - jitter) * 2.0, 0, 0.15))
    score += float(np.clip((8.5 - mfcc_entropy) * 0.03, 0, 0.12))
    return float(np.clip(score, 0, 0.95)), {
        "spectral_flatness": round(flatness, 4),
        "mfcc_delta_entropy": round(mfcc_entropy, 3),
        "f0_jitter": round(jitter, 4),
    }


def analyze_voice_file(path: Path) -> dict[str, Any]:
    try:
        y, sr = _load_audio(path)
    except Exception as exc:
        code = str(exc)
        if code in {"audio_too_short", "librosa_not_installed"}:
            return VoiceVerdict("INCONCLUSIVE", 0.0, 0.5, {}, [code]).as_dict() | {"error": code}
        return VoiceVerdict("INCONCLUSIVE", 0.0, 0.5, {}, ["load_failed"]).as_dict() | {"error": "load_failed"}

    notes: list[str] = ["MFCC-GNB XtractNet primary scorer"]
    duration = float(len(y)) / sr

    bundle = load_bundle()
    try:
        bundle = bundle or ensure_bundle()
        xn = predict_xtractnet(y, sr, bundle)
        synthetic_score = float(xn["synthetic_probability"])
        signals = {
            "duration_sec": round(duration, 2),
            "xtractnet_synthetic_prob": round(synthetic_score, 4),
            "xtractnet_human_prob": round(float(xn["human_probability"]), 4),
            "mfcc_feature_dim": xn.get("mfcc_dim"),
            "nmf_components": xn.get("nmf_components"),
        }
        if bundle.meta.get("source"):
            notes.append(f"weights: {bundle.meta['source']}")
        else:
            notes.append("weights: bootstrap (run train_xtractnet_from_repo.py for SarthakAgase data)")
    except Exception as exc:
        notes.append(f"xtractnet_unavailable:{type(exc).__name__}")
        synthetic_score = 0.5
        signals = {"duration_sec": round(duration, 2)}
        bundle = bundle or type("B", (), {"meta": {}})()

    heur_score, heur = _heuristic_overlay(y, sr)
    trained = getattr(bundle, "meta", {}).get("version", 0) >= 2
    w_xn = 0.94 if trained else 0.82
    synthetic_score = float(np.clip(w_xn * synthetic_score + (1 - w_xn) * heur_score, 0.02, 0.98))
    signals.update(heur)
    signals["blend"] = {"xtractnet": w_xn, "prosody_heuristics": round(1 - w_xn, 2)}
    if trained:
        signals["cv_accuracy"] = getattr(bundle, "meta", {}).get("cv_accuracy_mean")

    thresh_syn = 0.55 if trained else 0.58
    thresh_auth = 0.40 if trained else 0.42

    if synthetic_score >= thresh_syn:
        status = "SYNTHETIC"
        confidence = synthetic_score
        notes.append("Clone / TTS profile per XtractNet fusion")
    elif synthetic_score <= thresh_auth:
        status = "AUTHENTIC"
        confidence = 1.0 - synthetic_score
        notes.append("Human speech manifold (GNB + NMF features)")
    else:
        status = "INCONCLUSIVE"
        confidence = 0.5 + abs(0.5 - synthetic_score) * 0.35
        notes.append("Borderline — provide 5–15 s clean speech")

    return VoiceVerdict(status, confidence, synthetic_score, signals, notes).as_dict()