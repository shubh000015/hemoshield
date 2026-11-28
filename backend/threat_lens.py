from __future__ import annotations

import hashlib
import ipaddress
import math
import re
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cv2
import httpx
import numpy as np

SUSPICIOUS_TLDS = {
    "zip",
    "mov",
    "rest",
    "gq",
    "cf",
    "tk",
    "buzz",
    "icu",
    "monster",
    "sbs",
    "lat",
    "shop",
}
SUSPICIOUS_WORDS = re.compile(
    r"(login|signin|verify|account|secure|wallet|password|update|billing|support|confirm|otp|2fa)",
    re.I,
)
URL_IN_TEXT = re.compile(r"https?://[^\s<>\"']+", re.I)


def _entropy(data: bytes) -> float:
    if not data:
        return 0.0
    freq = [0] * 256
    for b in data:
        freq[b] += 1
    ent = 0.0
    n = len(data)
    for c in freq:
        if c:
            p = c / n
            ent -= p * math.log2(p)
    return ent


def _normalize_url(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        raise ValueError("empty_url")
    if not re.match(r"^https?://", raw, re.I):
        raw = "https://" + raw
    return raw


def _url_heuristics(url: str) -> tuple[float, list[str], dict[str, Any]]:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    reasons: list[str] = []
    risk = 0.0
    meta: dict[str, Any] = {"host": host, "scheme": parsed.scheme}

    if not host:
        return 0.9, ["unparseable_host"], meta

    if "@" in url.split("//", 1)[-1]:
        risk += 0.25
        reasons.append("credential_smuggling_in_url")

    if host.startswith("xn--"):
        risk += 0.35
        reasons.append("punycode_homoglyph")

    try:
        ipaddress.ip_address(host)
        risk += 0.3
        reasons.append("raw_ip_host")
    except ValueError:
        pass

    labels = host.split(".")
    if len(labels) >= 4:
        risk += 0.15
        reasons.append("deep_subdomain_chain")

    tld = labels[-1] if labels else ""
    if tld in SUSPICIOUS_TLDS:
        risk += 0.2
        reasons.append(f"suspicious_tld_{tld}")

    path_q = (parsed.path or "") + (parsed.query or "")
    if SUSPICIOUS_WORDS.search(path_q) or SUSPICIOUS_WORDS.search(host):
        risk += 0.18
        reasons.append("phishing_lexicon")

    if len(url) > 120:
        risk += 0.12
        reasons.append("overlong_url")

    if re.search(r"\d{4,}", host):
        risk += 0.1
        reasons.append("numeric_host_noise")

    meta["labels"] = len(labels)
    return float(min(0.95, risk)), reasons, meta


async def _urlhaus_lookup(url: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(
                "https://urlhaus-api.abuse.ch/v1/url/",
                data={"url": url},
            )
            if r.status_code != 200:
                return {"available": False, "status": "api_error"}
            body = r.json()
            if body.get("query_status") == "ok":
                data = body.get("urlhaus_reference") or body
                online = str(data.get("url_status", "")).lower() == "online"
                return {
                    "available": True,
                    "listed": True,
                    "malicious": online,
                    "threat": data.get("threat") or data.get("url_type"),
                    "tags": data.get("tags", ""),
                    "source": "urlhaus.abuse.ch",
                }
            return {"available": True, "listed": False, "malicious": False, "source": "urlhaus.abuse.ch"}
    except Exception as exc:
        return {"available": False, "error": str(exc)[:120]}


async def scan_url(raw: str) -> dict[str, Any]:
    url = _normalize_url(raw)
    heur_risk, heur_reasons, meta = _url_heuristics(url)
    intel = await _urlhaus_lookup(url)

    risk = heur_risk
    reasons = list(heur_reasons)
    if intel.get("malicious"):
        risk = max(risk, 0.92)
        reasons.append("urlhaus_malware_listing")
    elif intel.get("listed"):
        risk = max(risk, 0.75)
        reasons.append("urlhaus_historical_listing")

    if risk >= 0.7:
        status = "MALICIOUS"
    elif risk >= 0.45:
        status = "SUSPICIOUS"
    elif risk <= 0.2 and not reasons:
        status = "CLEAN"
    else:
        status = "UNKNOWN"

    return {
        "target": url,
        "kind": "url",
        "status": status,
        "risk_score": round(risk, 3),
        "confidence": round(0.55 + min(0.4, risk * 0.45), 3),
        "reasons": reasons,
        "heuristics": meta,
        "intel": intel,
    }


def _decode_qr(image_bytes: bytes) -> list[str]:
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("invalid_image")
    det = cv2.QRCodeDetector()
    if hasattr(det, "detectAndDecodeMulti"):
        ok, decoded, _, _ = det.detectAndDecodeMulti(img)
        if ok and decoded is not None:
            return [d for d in decoded if d]
    data, _, _ = det.detectAndDecode(img)
    return [data] if data else []


async def scan_qr_image(image_bytes: bytes) -> dict[str, Any]:
    try:
        payloads = _decode_qr(image_bytes)
    except ValueError:
        return {"kind": "qr", "status": "INCONCLUSIVE", "error": "invalid_image", "payloads": []}

    if not payloads:
        return {
            "kind": "qr",
            "status": "CLEAN",
            "payloads": [],
            "notes": ["no_qr_detected"],
            "risk_score": 0.0,
        }

    child_scans = []
    max_risk = 0.0
    reasons: list[str] = []
    for p in payloads:
        if re.match(r"^https?://", p, re.I):
            sub = await scan_url(p)
            child_scans.append(sub)
            max_risk = max(max_risk, sub.get("risk_score", 0))
            if sub.get("status") in {"MALICIOUS", "SUSPICIOUS"}:
                reasons.append(f"embedded_url_{sub.get('status', '').lower()}")
        else:
            child_scans.append({"kind": "qr_payload", "payload": p[:500]})
            if SUSPICIOUS_WORDS.search(p):
                max_risk = max(max_risk, 0.5)
                reasons.append("suspicious_text_payload")

    if max_risk >= 0.7:
        status = "MALICIOUS"
    elif max_risk >= 0.45:
        status = "SUSPICIOUS"
    elif not reasons:
        status = "CLEAN"
    else:
        status = "UNKNOWN"

    return {
        "kind": "qr",
        "status": status,
        "risk_score": round(max_risk, 3),
        "payloads": payloads,
        "reasons": reasons,
        "url_scans": child_scans,
    }


async def _malwarebazaar_lookup(sha256: str) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(
                "https://mb-api.abuse.ch/api/v1/",
                data={"query": "get_info", "hash": sha256},
            )
            if r.status_code != 200:
                return {"available": False}
            body = r.json()
            if body.get("query_status") == "ok":
                data = body.get("data", [{}])[0] if isinstance(body.get("data"), list) else body.get("data", {})
                return {
                    "available": True,
                    "known_malware": True,
                    "signature": data.get("signature"),
                    "malware_family": data.get("malware_family"),
                    "file_type": data.get("file_type"),
                    "source": "malwarebazaar.abuse.ch",
                }
            return {"available": True, "known_malware": False, "source": "malwarebazaar.abuse.ch"}
    except Exception as exc:
        return {"available": False, "error": str(exc)[:120]}


def scan_file_bytes(data: bytes, filename: str) -> dict[str, Any]:
    name = Path(filename or "upload.bin").name
    ext = Path(name).suffix.lower()
    sha256 = hashlib.sha256(data).hexdigest()
    ent = _entropy(data[: min(len(data), 512_000)])

    reasons: list[str] = []
    risk = 0.0

    if ent > 7.6 and ext not in {".zip", ".7z", ".gz", ".png", ".jpg", ".jpeg"}:
        risk += 0.2
        reasons.append("high_entropy_packed")

    if re.search(r"\.(pdf|docx?|xlsx?)\\.(exe|js|vbs|bat|cmd)$", name, re.I):
        risk += 0.55
        reasons.append("double_extension_trap")

    dangerous = {".exe", ".dll", ".scr", ".js", ".vbs", ".bat", ".cmd", ".ps1", ".iso", ".lnk", ".hta", ".jar"}
    if ext in dangerous:
        risk += 0.35
        reasons.append(f"high_risk_extension{ext}")

    embedded_urls: list[str] = []
    if ext in {".txt", ".html", ".htm", ".csv", ".xml", ".json", ".md"}:
        try:
            text = data.decode("utf-8", errors="ignore")[:200_000]
            embedded_urls = URL_IN_TEXT.findall(text)[:20]
            if embedded_urls:
                reasons.append("embedded_urls_in_file")
                risk += 0.15
        except Exception:
            pass

    zip_report = None
    if ext == ".zip":
        try:
            from io import BytesIO

            bio = BytesIO(data)
            if not zipfile.is_zipfile(bio):
                raise ValueError("not_zip")
            bio.seek(0)
            with zipfile.ZipFile(bio) as zf:
                entries = zf.namelist()[:50]
                risky = [e for e in entries if Path(e).suffix.lower() in dangerous]
                if risky:
                    risk += 0.4
                    reasons.append("zip_contains_executable")
                zip_report = {"entries": entries[:25], "risky": risky[:10]}
        except Exception:
            pass

    async def intel():
        return await _malwarebazaar_lookup(sha256)

    return {
        "kind": "file",
        "filename": name,
        "sha256": sha256,
        "size_bytes": len(data),
        "entropy": round(ent, 3),
        "extension": ext,
        "reasons": reasons,
        "risk_score": round(min(0.95, risk), 3),
        "embedded_urls": embedded_urls,
        "zip_report": zip_report,
        "_intel_coro": intel,
    }


async def finalize_file_scan(partial: dict[str, Any]) -> dict[str, Any]:
    coro = partial.pop("_intel_coro", None)
    intel = await coro() if coro else {"available": False}
    risk = partial.get("risk_score", 0)
    reasons = list(partial.get("reasons", []))
    if intel.get("known_malware"):
        risk = max(risk, 0.95)
        reasons.append("malwarebazaar_known_sample")

    if risk >= 0.7:
        status = "MALICIOUS"
    elif risk >= 0.45:
        status = "SUSPICIOUS"
    elif risk <= 0.2 and not reasons:
        status = "CLEAN"
    else:
        status = "UNKNOWN"

    partial["status"] = status
    partial["risk_score"] = round(risk, 3)
    partial["confidence"] = round(0.55 + min(0.4, risk * 0.45), 3)
    partial["reasons"] = reasons
    partial["intel"] = intel
    return partial