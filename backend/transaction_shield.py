from __future__ import annotations

import joblib
import re
from pathlib import Path
from typing import Any

from shield_text import BENEFICIARY_CHANGE, PAYMENT, format_feature_vector, text_features

MODEL_PATH = Path(__file__).resolve().parent / "models" / "transaction_shield_rf.joblib"
CRYPTO = re.compile(r"\b(bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b|0x[a-fA-F0-9]{40}\b")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
_bundle: dict | None = None


def _load() -> dict | None:
    global _bundle
    if _bundle is not None:
        return _bundle
    if not MODEL_PATH.exists():
        return None
    _bundle = joblib.load(MODEL_PATH)
    return _bundle


def analyze_transaction(text: str, dom: dict[str, Any], page_url: str = "") -> dict[str, Any]:
    dom = dom or {}
    t = text[:120_000]
    feats = format_feature_vector(dom, t)
    reasons: list[str] = []

    if dom.get("payment_field_count", 0) >= 2:
        reasons.append("multiple_payment_inputs")
    if dom.get("iban_detected") or IBAN.search(t):
        reasons.append("iban_or_wire_details")
        feats["has_iban"] = 1.0
    if dom.get("crypto_address") or CRYPTO.search(t):
        reasons.append("crypto_wallet_visible")
        feats["has_crypto_address"] = 1.0
    if BENEFICIARY_CHANGE.search(t):
        reasons.append("beneficiary_change_language")
    if PAYMENT.search(t) and feats.get("urgency_hits", 0) > 0:
        reasons.append("urgent_payment_language")

    bundle = _load()
    ml_prob = None
    if bundle:
        vec = bundle["vectorizer"]
        clf = bundle["model"]
        sample = f"{page_url}\n{t[:4000]}"
        X = vec.transform([sample])
        proba = clf.predict_proba(X)[0]
        ml_prob = float(proba[1]) if len(proba) > 1 else float(proba[0])

    heuristic = min(
        0.95,
        0.15 * len(reasons)
        + 0.2 * (1 if feats.get("has_iban") else 0)
        + 0.25 * (1 if feats.get("has_crypto_address") else 0)
        + 0.1 * min(3, feats.get("beneficiary_hits", 0)),
    )
    risk = heuristic
    if ml_prob is not None:
        risk = 0.5 * heuristic + 0.5 * ml_prob

    if risk >= 0.65:
        status = "BLOCK_ADVICE"
    elif risk >= 0.38:
        status = "CAUTION"
    else:
        status = "OK"

    return {
        "module": "transaction_shield",
        "status": status,
        "risk_score": round(risk, 3),
        "ml_probability": round(ml_prob, 3) if ml_prob is not None else None,
        "reasons": reasons,
        "advice": _advice(status, reasons),
        "page_url": page_url,
    }


def _advice(status: str, reasons: list[str]) -> str:
    if status == "BLOCK_ADVICE":
        return "This payment context looks fraudulent (beneficiary change, crypto, or high-risk transfer language). Stop before paying."
    if status == "CAUTION":
        return "Verify payee and amount out-of-band (phone number from your bank statement, not this page)."
    return "No strong payment-fraud signals in page structure or text."