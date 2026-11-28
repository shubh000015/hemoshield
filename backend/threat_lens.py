from __future__ import annotations

import hashlib
import ipaddress
import math
import os
import re
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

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

MULTI_PART_TLDS = frozenset(
    {
        "co.uk",
        "co.jp",
        "co.in",
        "com.au",
        "com.br",
        "com.mx",
        "org.uk",
        "ac.uk",
    }
)
TRUSTED_REGISTRABLE = frozenset(
    {
        "google.com",
        "github.com",
        "microsoft.com",
        "apple.com",
        "amazon.com",
        "aws.amazon.com",
        "wikipedia.org",
        "mozilla.org",
        "stackoverflow.com",
        "linkedin.com",
        "youtube.com",
        "reddit.com",
        "wikipedia.org",
        "nist.gov",
        "python.org",
    }
)
PROTECTED_BRANDS: dict[str, frozenset[str]] = {
    "amazon": frozenset({"amazon.com", "amazon.in", "amazon.co.uk", "amazon.de", "amazon.ca"}),
    "apple": frozenset({"apple.com", "icloud.com"}),
    "chase": frozenset({"chase.com"}),
    "facebook": frozenset({"facebook.com", "fb.com", "meta.com", "instagram.com"}),
    "google": frozenset({"google.com", "gmail.com", "youtube.com", "googlegroups.com"}),
    "microsoft": frozenset({"microsoft.com", "live.com", "office.com", "office365.com", "outlook.com"}),
    "netflix": frozenset({"netflix.com"}),
    "paypal": frozenset({"paypal.com", "paypal.me", "paypalobjects.com"}),
    "wellsfargo": frozenset({"wellsfargo.com"}),
}
FREE_SUBDOMAIN_HOSTS = re.compile(
    r"\.(pages\.dev|vercel\.app|netlify\.app|web\.app|firebaseapp\.com|"
    r"glitch\.me|godaddysites\.com|wixsite\.com|blogspot\.com|wordpress\.com)",
    re.I,
)
URL_SHORTENERS = re.compile(r"^([a-z0-9-]+\.)?(bit\.ly|t\.co|tinyurl\.com|goo\.gl|ow\.ly|is\.gd|buff\.ly)$", re.I)


def _abuse_ch_auth_key() -> str:
    return (
        os.environ.get("ABUSE_CH_AUTH_KEY", "").strip()
        or os.environ.get("URLHAUS_AUTH_KEY", "").strip()
        or os.environ.get("MALWAREBAZAAR_AUTH_KEY", "").strip()
    )


def abuse_ch_intel_configured() -> bool:
    return bool(_abuse_ch_auth_key())


def _registrable_domain(host: str) -> str:
    host = (host or "").lower().rstrip(".")
    parts = host.split(".")
    if len(parts) < 2:
        return host
    suffix2 = ".".join(parts[-2:])
    if suffix2 in MULTI_PART_TLDS and len(parts) >= 3:
        return ".".join(parts[-3:])
    return suffix2


def _host_trusted(host: str) -> bool:
    return _registrable_domain(host) in TRUSTED_REGISTRABLE


def _deleet(text: str) -> str:
    return text.translate(str.maketrans("01345", "oleas"))


def _brand_impersonation(host: str) -> tuple[float, list[str]]:
    reg = _registrable_domain(host)
    labels = host.lower().split(".")
    sld = labels[-2] if len(labels) >= 2 else host
    fold = host.replace("-", "").replace(".", "")
    deleet_sld = _deleet(sld)
    reasons: list[str] = []
    risk = 0.0
    for brand, legit in PROTECTED_BRANDS.items():
        if reg in legit:
            continue
        hit = False
        if brand in sld or brand in deleet_sld or brand in fold:
            hit = True
        elif abs(len(sld) - len(brand)) <= 2 and (brand[:4] in sld or brand[:4] in deleet_sld):
            hit = True
        if hit:
            risk = max(risk, 0.68)
            reasons.append(f"brand_impersonation_{brand}")
    return risk, reasons


def _classify_status(risk: float, reasons: list[str], intel: dict, *, trusted: bool) -> str:
    flags = intel.get("flags") or {}
    if intel.get("malicious") or intel.get("known_malware") or flags.get("malware_intel"):
        if risk >= 0.5:
            return "MALICIOUS"
    if flags.get("phishing_intel") or any("phishtank" in r or "google_safe_browsing" in r for r in reasons):
        return "MALICIOUS" if risk >= 0.55 else "SUSPICIOUS"
    if risk >= 0.68:
        return "MALICIOUS"
    if risk >= 0.35:
        return "SUSPICIOUS"
    if intel.get("listed"):
        return "SUSPICIOUS"
    if trusted and risk < 0.12 and not any(r.startswith("brand_") for r in reasons):
        return "CLEAN"
    probe_only = all(r.startswith("probe_") or r.startswith("phishing_lexicon_path") for r in reasons)
    if trusted and risk < 0.15 and probe_only:
        return "CLEAN"
    if not reasons and risk < 0.06 and not flags.get("probe_signals"):
        return "LOW_RISK"
    if risk < 0.22:
        return "UNKNOWN"
    return "UNKNOWN"


def _verdict_summary(status: str, risk: float, reasons: list[str], intel: dict, *, trusted: bool) -> str:
    flags = intel.get("flags") or {}
    hits = []
    for src in intel.get("sources") or []:
        if src.get("malicious") or (src.get("listed") and src.get("label") not in ("clear", None)):
            hits.append(src.get("id", "source"))
    if flags.get("phishing_intel"):
        return f"Phishing confirmed or strongly indicated ({', '.join(hits) or 'intel + heuristics'})."
    if flags.get("malware_intel") or intel.get("malicious"):
        return "Malware or abuse listing matched on threat feeds."
    if status == "MALICIOUS":
        return "High combined risk: live page probe, heuristics, and/or threat feeds."
    if status == "SUSPICIOUS":
        return "Credential-theft patterns or brand mismatch detected — do not enter passwords."
    if status == "CLEAN" and trusted:
        return "Trusted domain; live probe and heuristics show no abuse signals."
    if status == "LOW_RISK":
        return "No feed hits and no strong probe/heuristic signals — typical benign site, not a guarantee."
    if flags.get("probe_signals"):
        return "Live page check found suspicious patterns; feeds did not fully confirm."
    return "Mixed or weak signals — review sources and reasons below."


def _scan_confidence(status: str, risk: float, reasons: list[str], intel: dict, *, trusted: bool) -> float:
    n = len(reasons)
    flags = intel.get("flags") or {}
    if flags.get("phishing_intel") or flags.get("malware_intel"):
        return round(min(0.97, 0.88 + min(0.08, n * 0.02)), 3)
    if intel.get("malicious") or intel.get("known_malware"):
        return round(min(0.96, 0.86 + min(0.1, n * 0.03)), 3)
    if status == "MALICIOUS":
        return round(min(0.94, 0.68 + risk * 0.28 + n * 0.04), 3)
    if status == "SUSPICIOUS":
        return round(min(0.9, 0.55 + risk * 0.38 + n * 0.05), 3)
    if status == "CLEAN":
        if trusted:
            return round(min(0.9, 0.82 + (0.12 - risk) * 0.3), 3)
        return round(min(0.75, 0.6 + (0.15 - risk) * 0.5), 3)
    if status == "LOW_RISK":
        return round(min(0.62, 0.48 + (0.08 - risk) * 0.4), 3)
    if status == "UNVERIFIED":
        if intel.get("available") and not intel.get("listed"):
            return round(min(0.58, 0.42 + risk * 0.25 + n * 0.04), 3)
        return round(min(0.52, 0.38 + risk * 0.2), 3)
    if intel.get("status") == "auth_required":
        return round(min(0.62, 0.22 + risk * 0.35 + n * 0.06), 3)
    if not intel.get("available"):
        return round(min(0.72, 0.34 + risk * 0.42 + n * 0.07), 3)
    return round(min(0.78, 0.48 + risk * 0.35 + n * 0.05), 3)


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

    is_ip = False
    try:
        ipaddress.ip_address(host)
        risk += 0.3
        reasons.append("raw_ip_host")
        is_ip = True
    except ValueError:
        pass

    labels = host.split(".")
    if not is_ip and len(labels) >= 4:
        risk += 0.15
        reasons.append("deep_subdomain_chain")

    tld = labels[-1] if labels else ""
    if tld in SUSPICIOUS_TLDS:
        risk += 0.2
        reasons.append(f"suspicious_tld_{tld}")

    path_q = (parsed.path or "") + (parsed.query or "")
    lex_host = SUSPICIOUS_WORDS.search(host)
    lex_path = SUSPICIOUS_WORDS.search(path_q)
    if lex_host:
        risk += 0.24
        reasons.append("phishing_lexicon_host")
    elif lex_path:
        risk += 0.16
        reasons.append("phishing_lexicon_path")

    brand_risk, brand_reasons = _brand_impersonation(host)
    if brand_risk:
        risk = max(risk, brand_risk)
        reasons.extend(brand_reasons)

    if FREE_SUBDOMAIN_HOSTS.search(host) and (lex_host or lex_path):
        risk += 0.22
        reasons.append("free_hosting_with_login_bait")

    if len(url) > 120:
        risk += 0.12
        reasons.append("overlong_url")

    if re.search(r"\d{4,}", host):
        risk += 0.1
        reasons.append("numeric_host_noise")

    sld = labels[-2] if len(labels) >= 2 else host
    if sld.count("-") >= 2:
        risk += 0.14
        reasons.append("hyphen_stuffed_hostname")

    if URL_SHORTENERS.search(host) and (lex_host or lex_path):
        risk += 0.28
        reasons.append("shortener_with_bait_path")

    trusted = _host_trusted(host)
    if not trusted and lex_path and not lex_host and path_q:
        risk += 0.08
        reasons.append("login_path_untrusted_domain")
    if trusted and not brand_reasons and not lex_host:
        path_only = set(reasons) <= {"phishing_lexicon_path"}
        if path_only:
            risk *= 0.25
        elif risk < 0.2:
            risk *= 0.6

    meta["labels"] = len(labels)
    meta["registrable_domain"] = _registrable_domain(host)
    meta["trusted_brand_host"] = trusted
    return float(min(0.95, risk)), reasons, meta


async def _urlhaus_lookup(url: str) -> dict[str, Any]:
    auth = _abuse_ch_auth_key()
    headers = {"Auth-Key": auth} if auth else {}
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(
                "https://urlhaus-api.abuse.ch/v1/url/",
                data={"url": url},
                headers=headers,
            )
            if r.status_code == 401:
                return {
                    "available": False,
                    "status": "auth_required",
                    "hint": "Set ABUSE_CH_AUTH_KEY (free at https://auth.abuse.ch/)",
                    "source": "urlhaus.abuse.ch",
                }
            if r.status_code != 200:
                return {"available": False, "status": "api_error", "http_status": r.status_code}
            body = r.json()
            qs = body.get("query_status")
            if qs == "ok":
                data = body if isinstance(body.get("urlhaus_reference"), str) else body
                if not isinstance(data.get("url_status"), str) and body.get("id"):
                    data = body
                online = str(data.get("url_status", "online")).lower() == "online"
                return {
                    "available": True,
                    "listed": True,
                    "malicious": online,
                    "threat": data.get("threat") or data.get("url_type"),
                    "tags": data.get("tags", ""),
                    "source": "urlhaus.abuse.ch",
                }
            if qs == "no_results":
                return {"available": True, "listed": False, "malicious": False, "source": "urlhaus.abuse.ch"}
            return {"available": False, "status": qs or "api_error", "source": "urlhaus.abuse.ch"}
    except Exception as exc:
        return {"available": False, "error": str(exc)[:120]}


async def scan_url(raw: str) -> dict[str, Any]:
    from url_reputation import apply_reputation_to_scan, collect_url_reputation

    url = _normalize_url(raw)
    heur_risk, heur_reasons, meta = _url_heuristics(url)
    reputation = await collect_url_reputation(url)
    risk, reasons, intel, notes = apply_reputation_to_scan(heur_risk, heur_reasons, reputation)

    trusted = bool(meta.get("trusted_brand_host"))
    status = _classify_status(risk, reasons, intel, trusted=trusted)
    flags = intel.get("flags") or {}
    if flags.get("phishing_intel") or flags.get("malware_intel"):
        notes.append("threat_feed_hit")
    probe = next((s for s in intel.get("sources") or [] if s.get("id") == "live_probe"), None)
    if probe and probe.get("page_title"):
        intel["probe_title"] = probe.get("page_title")
        intel["final_url"] = probe.get("final_url")

    return {
        "target": url,
        "kind": "url",
        "status": status,
        "risk_score": round(risk, 3),
        "confidence": _scan_confidence(status, risk, reasons, intel, trusted=trusted),
        "verdict_summary": _verdict_summary(status, risk, reasons, intel, trusted=trusted),
        "reasons": reasons,
        "notes": notes,
        "heuristics": meta,
        "intel": intel,
        "sources": intel.get("sources", []),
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
    auth = _abuse_ch_auth_key()
    headers = {"Auth-Key": auth} if auth else {}
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(
                "https://mb-api.abuse.ch/api/v1/",
                data={"query": "get_info", "hash": sha256},
                headers=headers,
            )
            if r.status_code == 401:
                return {"available": False, "status": "auth_required", "source": "malwarebazaar.abuse.ch"}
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

    status = _classify_status(risk, reasons, intel, trusted=False)
    partial["status"] = status
    partial["risk_score"] = round(risk, 3)
    partial["confidence"] = _scan_confidence(status, risk, reasons, intel, trusted=False)
    partial["reasons"] = reasons
    partial["intel"] = intel
    return partial