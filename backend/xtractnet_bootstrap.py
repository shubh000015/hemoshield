"""Bootstrap MFCC-GNB XtractNet weights from paired authentic/synthetic audio proxies."""

from __future__ import annotations

import numpy as np

from mfcc_gnb_xtractnet import (
    N_MFCC,
    XtractNetBundle,
    extract_mfcc_vector,
    save_bundle,
    train_xtractnet_from_arrays,
)


def _synthetic_utterance(sr: int, duration: float, kind: str) -> np.ndarray:
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    f0 = 140 + 40 * np.sin(2 * np.pi * 0.35 * t)
    phase = np.cumsum(2 * np.pi * f0 / sr)
    y = 0.4 * np.sin(phase)
    if kind == "real":
        y += 0.06 * np.random.randn(n)
        y += 0.03 * np.sin(2 * np.pi * 700 * t) * np.random.randn(n)
        y *= 0.85 + 0.15 * np.sin(2 * np.pi * 2.7 * t) ** 2
    else:
        y = 0.45 * np.sin(phase)
        y = np.sign(y) * (np.abs(y) ** 0.92)
        y += 0.01 * np.random.randn(n)
    return y.astype(np.float32)


def bootstrap_training_matrix(sr: int = 16_000, per_class: int = 120) -> tuple[np.ndarray, np.ndarray]:
    import librosa

    rows = []
    labels = []
    for i in range(per_class):
        for kind, label in (("real", 0), ("fake", 1)):
            dur = 2.0 + 0.4 * (i % 7)
            y = _synthetic_utterance(sr, dur, kind)
            if kind == "fake" and i % 3 == 0:
                y = librosa.effects.pitch_shift(y, sr=sr, n_steps=0.5)
            if kind == "fake" and i % 5 == 0:
                y = librosa.effects.time_stretch(y, rate=1.03)
            vec = extract_mfcc_vector(y, sr, N_MFCC)
            rows.append(vec)
            labels.append(label)
    return np.vstack(rows), np.asarray(labels, dtype=np.int64)


def bootstrap_and_save() -> XtractNetBundle:
    X, y = bootstrap_training_matrix()
    bundle = train_xtractnet_from_arrays(X, y)
    save_bundle(bundle)
    return bundle


if __name__ == "__main__":
    bootstrap_and_save()
    print("saved", "models/voice_xtractnet.joblib")