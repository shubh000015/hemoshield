from __future__ import annotations

import joblib
from pathlib import Path
from typing import Any

from shield_text import format_feature_vector, text_features

MODEL_PATH = Path(__file__).resolve().parent / "models" / "scamsense_rf.joblib"
_bundle: dict | None = None


def _load() -> dict | None:
    global _bundle
    if _bundle is not None:
        return _bundle
    if not MODEL_PATH.exists():
        return None
    _bundle = joblib.load(MODEL_PATH)
    return _bundle


def analyze_scamsense(text: str, dom: dict[str, Any] | None = None) -> dict[str, Any]:
    dom = dom or {}
    feats = text_features(text)
    tags: list[str] = []
    if feats["urgency_hits"]:
        tags.append("urgency")
    if feats["coercion_hits"]:
        tags.append("coercion")
    if feats["authority_hits"]:
        tags.append("authority_impersonation")
    if feats["manipulation_hits"]:
        tags.append("manipulation")
    if feats["payment_hits"]:
        tags.append("payment_pressure")

    bundle = _load()
    ml_prob = None
    if bundle and text.strip():
        vec = bundle["vectorizer"]
        clf = bundle["model"]
        X = vec.transform([text[:80_000]])
        proba = clf.predict_proba(X)[0]
        ml_prob = float(proba[1]) if proba.shape[0] > 1 else float(proba[0])

    pattern = feats["pattern_score"]
    risk = pattern
    if ml_prob is not None:
        risk = 0.45 * pattern + 0.55 * ml_prob

    status = "LOW"
    if risk >= 0.72:
        status = "HIGH"
    elif risk >= 0.42:
        status = "MEDIUM"

    return {
        "module": "scamsense",
        "status": status,
        "risk_score": round(min(0.98, risk), 3),
        "ml_probability": round(ml_prob, 3) if ml_prob is not None else None,
        "pattern_features": feats,
        "tags": tags,
        "advice": _advice(status, tags),
        "dom_signals": format_feature_vector(dom, text),
    }


def _advice(status: str, tags: list[str]) -> str:
    if status == "HIGH":
        return "High-pressure social engineering patterns detected. Pause and verify through an official channel."
    if status == "MEDIUM":
        return "This page uses urgency or authority language. Do not share codes, passwords, or send money yet."
    if tags:
        return "Some influence patterns present; double-check before acting."
    return "No strong social-engineering patterns in visible text."