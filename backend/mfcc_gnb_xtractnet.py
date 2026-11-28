"""
MFCC-GNB XtractNet — MFCC features → GNB refinement → NMF enhancement → GNB classifier.

Architecture follows Gujjar et al. (IEEE Access 2024) / hybrid MFCC + Gaussian Naive Bayes +
Non-negative Matrix Factorization, aligned with open MFCC+GNB voice-deepfake workflows
(e.g. github.com/SarthakAgase/DeepFake-Voice-Detection).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np

try:
    import librosa
except ImportError:
    librosa = None

try:
    from sklearn.decomposition import NMF
    from sklearn.naive_bayes import GaussianNB
    from sklearn.preprocessing import StandardScaler
except ImportError:
    NMF = None
    GaussianNB = None
    StandardScaler = None

log = logging.getLogger("hemoshield.xtractnet")

MODEL_PATH = Path(__file__).resolve().parent / "models" / "voice_xtractnet.joblib"
N_MFCC = 20
N_NMF = 16


class XtractNetBundle:
    def __init__(self, scaler, gnb_refine, nmf, gnb_classifier, meta: dict):
        self.scaler = scaler
        self.gnb_refine = gnb_refine
        self.nmf = nmf
        self.gnb_classifier = gnb_classifier
        self.meta = meta


def extract_mfcc_vector(y: np.ndarray, sr: int, n_mfcc: int = N_MFCC) -> np.ndarray:
    if librosa is None:
        raise RuntimeError("librosa_not_installed")
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc)
    d1 = librosa.feature.delta(mfcc)
    d2 = librosa.feature.delta(mfcc, order=2)
    parts: list[np.ndarray] = []
    for mat in (mfcc, d1, d2):
        parts.append(np.mean(mat, axis=1))
        parts.append(np.std(mat, axis=1))
    return np.concatenate(parts).astype(np.float64)


def _nonnegative_projection(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    shifted = x - x.min() + 1e-6
    return shifted


def _gnb_refine_features(x: np.ndarray, gnb: GaussianNB) -> np.ndarray:
    """GNB refinement: scale MFCC stats by class separation + append posterior."""
    x2 = x.reshape(1, -1)
    proba = gnb.predict_proba(x2)[0]
    refined = x.copy()
    if hasattr(gnb, "theta_") and len(gnb.classes_) > 1:
        delta = np.abs(gnb.theta_[1] - gnb.theta_[0])
        weight = delta / (np.max(delta) + 1e-9)
        refined = refined * (1.0 + 0.35 * weight)
    refined = np.concatenate([refined, proba])
    return refined


def train_xtractnet_from_arrays(X: np.ndarray, y: np.ndarray) -> XtractNetBundle:
    if GaussianNB is None or NMF is None:
        raise RuntimeError("sklearn_not_installed")
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    gnb_refine = GaussianNB()
    gnb_refine.fit(Xs, y)

    refined_rows = []
    nn_blocks = []
    for row in Xs:
        r = _gnb_refine_features(row, gnb_refine)
        refined_rows.append(r)
        nn_blocks.append(_nonnegative_projection(row))
    X_ref = np.vstack(refined_rows)

    nmf = NMF(n_components=min(N_NMF, X.shape[1]), init="nndsvda", random_state=42, max_iter=800)
    W = nmf.fit_transform(np.vstack(nn_blocks))
    X_nmf = np.hstack([X_ref, W])

    clf = GaussianNB()
    clf.fit(X_nmf, y)
    meta = {"n_mfcc": N_MFCC, "n_nmf": nmf.n_components, "samples": int(len(y))}
    return XtractNetBundle(scaler, gnb_refine, nmf, clf, meta)


def load_bundle() -> XtractNetBundle | None:
    if not MODEL_PATH.is_file():
        return None
    try:
        return joblib.load(MODEL_PATH)
    except Exception:
        log.exception("xtractnet_load_failed")
        return None


def save_bundle(bundle: XtractNetBundle) -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)


def predict_xtractnet(y: np.ndarray, sr: int, bundle: XtractNetBundle) -> dict[str, Any]:
    raw = extract_mfcc_vector(y, sr)
    xs = bundle.scaler.transform(raw.reshape(1, -1))[0]
    refined = _gnb_refine_features(xs, bundle.gnb_refine)
    nn = _nonnegative_projection(xs)
    w = bundle.nmf.transform(nn.reshape(1, -1))
    feat = np.hstack([refined.reshape(1, -1), w])
    proba = bundle.gnb_classifier.predict_proba(feat)[0]
    syn = float(proba[1]) if proba.shape[0] > 1 else float(proba[0])
    label = int(np.argmax(proba))
    return {
        "synthetic_probability": syn,
        "human_probability": float(1.0 - syn),
        "predicted_class": "synthetic" if label == 1 else "authentic",
        "mfcc_dim": int(raw.size),
        "nmf_components": int(bundle.nmf.n_components_),
        "model_meta": bundle.meta,
    }


def ensure_bundle() -> XtractNetBundle:
    bundle = load_bundle()
    if bundle is not None:
        return bundle
    from xtractnet_bootstrap import bootstrap_and_save

    return bootstrap_and_save()