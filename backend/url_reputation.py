"""Parallel URL reputation: UrlHaus, Google Safe Browsing, PhishTank + fusion."""

from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from threat_lens import _abuse_ch_auth_key, _urlhaus_lookup
from url_probe import probe_url

GOLDEN_CONFIRMED = 0.94


def _phishtank_key() -> str:
    return os.environ.get("PHISHTANK_APP_KEY", "").strip()


def _gsb_key() -> str:
    return os.environ.get("GOOGLE_SAFE_BROWSING_API_KEY", "").strip()


def reputation_sources_configured() -> dict[str, bool]:
    return {
        "urlhaus": bool(_abuse_ch_auth_key()),
        "phishtank": bool(_phishtank_key()),
        "google_safe_browsing": bool(_gsb_key()),
        "live_probe": True,
    }


async def _google_safe_browsing(url: str) -> dict[str, Any]:
    key = _gsb_key()
    if not key:
        return {
            "id": "google_safe_browsing",
            "available": False,
            "status": "not_configured",
            "hint": "Set GOOGLE_SAFE_BROWSING_API_KEY (Google Cloud Safe Browsing API)",
        }
    payload = {
        "client": {"clientId": "hemoshield", "clientVersion": "1.0.0"},
        "threatInfo": {
            "threatTypes": [
                "MALWARE",
                "SOCIAL_ENGINEERING",
                "UNWANTED_SOFTWARE",
                "POTENTIALLY_HARMFUL_APPLICATION",
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(
                f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={key}",
                json=payload,
            )
            if r.status_code != 200:
                return {"id": "google_safe_browsing", "available": False, "status": "api_error", "http": r.status_code}
            body = r.json()
            matches = body.get("matches") or []
            if not matches:
                return {
                    "id": "google_safe_browsing",
                    "available": True,
                    "listed": False,
                    "malicious": False,
                    "label": "clear",
                }
            types = sorted({m.get("threatType", "UNKNOWN") for m in matches})
            is_phish = "SOCIAL_ENGINEERING" in types
            return {
                "id": "google_safe_browsing",
                "available": True,
                "listed": True,
                "malicious": True,
                "phishing": is_phish,
                "threat_types": types,
                "label": "flagged",
                "risk_boost": GOLDEN_CONFIRMED,
            }
    except Exception as exc:
        return {"id": "google_safe_browsing", "available": False, "error": str(exc)[:100]}


async def _phishtank(url: str) -> dict[str, Any]:
    key = _phishtank_key()
    headers = {"User-Agent": "phishtank/HemoShield"}
    data: dict[str, str] = {"url": url, "format": "json"}
    if key:
        data["app_key"] = key
    try:
        async with httpx.AsyncClient(timeout=14.0) as client:
            r = await client.post(
                "https://checkurl.phishtank.com/checkurl/",
                data=data,
                headers=headers,
            )
            if r.status_code != 200:
                return {"id": "phishtank", "available": False, "status": "api_error", "http": r.status_code}
            body = r.json()
            res = body.get("results") or {}
            in_db = str(res.get("in_database", "false")).lower() == "true"
            verified = str(res.get("verified", "no")).lower() in {"yes", "true", "1"}
            valid = str(res.get("valid", "false")).lower() in {"true", "1", "yes"}
            if in_db and not valid:
                return {
                    "id": "phishtank",
                    "available": True,
                    "listed": False,
                    "malicious": False,
                    "phishing": False,
                    "label": "stale_or_invalid_entry",
                }
            if in_db and verified and valid:
                return {
                    "id": "phishtank",
                    "available": True,
                    "listed": True,
                    "malicious": True,
                    "phishing": True,
                    "label": "verified_phish",
                    "phish_id": res.get("phish_id"),
                    "risk_boost": GOLDEN_CONFIRMED,
                }
            if in_db and valid and not verified:
                return {
                    "id": "phishtank",
                    "available": True,
                    "listed": True,
                    "malicious": False,
                    "phishing": False,
                    "label": "submitted_not_verified",
                    "risk_boost": 0.28,
                }
            return {"id": "phishtank", "available": True, "listed": False, "malicious": False, "label": "clear"}
    except Exception as exc:
        return {"id": "phishtank", "available": False, "error": str(exc)[:100]}


async def collect_url_reputation(url: str) -> dict[str, Any]:
    urlhaus_coro = _urlhaus_lookup(url)
    gsb_coro = _google_safe_browsing(url)
    pt_coro = _phishtank(url)
    probe_coro = probe_url(url)

    urlhaus, gsb, phishtank, probe = await asyncio.gather(
        urlhaus_coro, gsb_coro, pt_coro, probe_coro, return_exceptions=True
    )

    def _norm(item: Any, fallback_id: str) -> dict[str, Any]:
        if isinstance(item, Exception):
            return {"id": fallback_id, "available": False, "error": str(item)[:100]}
        return item

    uh = {**_norm(urlhaus, "urlhaus"), "id": "urlhaus"}
    sources = [
        uh,
        _norm(gsb, "google_safe_browsing"),
        _norm(phishtank, "phishtank"),
        {**_norm(probe, "live_probe"), "id": "live_probe"},
    ]

    return {"sources": sources, "urlhaus_legacy": uh}


def apply_reputation_to_scan(
    heur_risk: float,
    heur_reasons: list[str],
    reputation: dict[str, Any],
) -> tuple[float, list[str], dict[str, Any], list[str]]:
    """Merge feeds + probe into risk score and summary flags."""
    risk = heur_risk
    reasons = list(heur_reasons)
    notes: list[str] = []
    flags = {
        "malware_intel": False,
        "phishing_intel": False,
        "probe_signals": False,
        "any_feed_available": False,
    }

    for src in reputation.get("sources", []):
        sid = src.get("id", "")
        if src.get("available"):
            if sid != "live_probe":
                flags["any_feed_available"] = True

        boost = src.get("risk_boost")
        if src.get("malicious"):
            flags["malware_intel"] = True
            if src.get("phishing"):
                flags["phishing_intel"] = True
            risk = max(risk, float(boost or GOLDEN_CONFIRMED))
            reasons.append(f"{sid}_confirmed_threat")
        elif src.get("listed") and src.get("phishing"):
            flags["phishing_intel"] = True
            risk = max(risk, float(boost or 0.72))
            reasons.append(f"{sid}_phishing_listing")
        elif boost and float(boost) > 0.1 and sid != "live_probe":
            risk = max(risk, float(boost))
        elif sid == "urlhaus" and src.get("listed"):
            risk = max(risk, 0.75)
            reasons.append("urlhaus_historical_listing")
            flags["malware_intel"] = True

        if sid == "live_probe" and src.get("available") and src.get("status") == "ok":
            pr = float(src.get("risk_score") or 0)
            if pr > 0.05:
                flags["probe_signals"] = True
                risk = max(risk, pr)
                for r in src.get("reasons") or []:
                    tag = f"probe_{r}"
                    if tag not in reasons:
                        reasons.append(tag)

    intel = reputation.get("urlhaus_legacy") or {}
    return round(min(0.98, risk), 3), reasons, {**intel, "flags": flags, "sources": reputation.get("sources")}, notes