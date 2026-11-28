"""Shared text feature extraction for ScamSense & Transaction Shield."""

from __future__ import annotations

import re
from typing import Any

URGENCY = re.compile(
    r"\b(urgent|immediately|right\s+now|within\s+\d+\s+hours?|act\s+fast|"
    r"expire[sd]?|deadline|final\s+notice|last\s+chance)\b",
    re.I,
)
COERCION = re.compile(
    r"\b(do\s+not\s+tell|don't\s+tell|keep\s+this\s+secret|"
    r"confidential|wire\s+now|send\s+funds|pay\s+now|"
    r"arrest|legal\s+action|warrant|suspended)\b",
    re.I,
)
AUTHORITY = re.compile(
    r"\b(irs|police|fbi|bank\s+security|paypal\s+support|"
    r"microsoft\s+support|government|regulator)\b",
    re.I,
)
PAYMENT = re.compile(
    r"\b(wire\s+transfer|bank\s+transfer|beneficiary|"
    r"routing\s+number|iban|swift|crypto|bitcoin|usdt|"
    r"gift\s+card|western\s+union|moneygram|upi|"
    r"verify\s+card|update\s+payment)\b",
    re.I,
)
MANIPULATION = re.compile(
    r"\b(trust\s+me|only\s+way|guaranteed|cannot\s+wait|"
    r"family\s+emergency|hospital|locked\s+account)\b",
    re.I,
)
BENEFICIARY_CHANGE = re.compile(
    r"\b(new\s+bank\s+details|updated\s+account|"
    r"change\s+of\s+beneficiary|different\s+account|"
    r"pay\s+to\s+this\s+account\s+instead)\b",
    re.I,
)


def _hits(pattern: re.Pattern, text: str) -> int:
    return len(pattern.findall(text or ""))


def text_features(text: str) -> dict[str, Any]:
    t = (text or "")[:120_000]
    feats = {
        "len": len(t),
        "urgency_hits": _hits(URGENCY, t),
        "coercion_hits": _hits(COERCION, t),
        "authority_hits": _hits(AUTHORITY, t),
        "payment_hits": _hits(PAYMENT, t),
        "manipulation_hits": _hits(MANIPULATION, t),
        "beneficiary_hits": _hits(BENEFICIARY_CHANGE, t),
        "exclaim_density": t.count("!") / max(1, len(t) / 200),
        "upper_ratio": sum(1 for c in t if c.isupper()) / max(1, len(t)),
    }
    feats["pattern_score"] = min(
        1.0,
        0.08 * feats["urgency_hits"]
        + 0.1 * feats["coercion_hits"]
        + 0.07 * feats["authority_hits"]
        + 0.09 * feats["payment_hits"]
        + 0.08 * feats["manipulation_hits"]
        + 0.12 * feats["beneficiary_hits"],
    )
    return feats


def format_feature_vector(dom: dict[str, Any], text: str) -> dict[str, float]:
    f = text_features(text)
    f["form_payment_fields"] = float(dom.get("payment_field_count") or 0)
    f["password_fields"] = float(dom.get("password_field_count") or 0)
    f["hidden_fields"] = float(dom.get("hidden_field_count") or 0)
    f["external_script_hosts"] = float(dom.get("external_script_hosts") or 0)
    f["has_crypto_address"] = 1.0 if dom.get("crypto_address") else 0.0
    f["has_iban"] = 1.0 if dom.get("iban_detected") else 0.0
    return f