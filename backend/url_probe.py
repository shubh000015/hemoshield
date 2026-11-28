"""Safe HTTP probe: redirects, page title, password forms — phishing surface signals."""

from __future__ import annotations

import ipaddress
import re
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

from threat_lens import PROTECTED_BRANDS, _brand_impersonation, _host_trusted, _registrable_domain

BLOCKED_NETS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)

TITLE_TAG = re.compile(r"<title[^>]*>([^<]{1,256})</title>", re.I | re.S)
PASSWORD_INPUT = re.compile(r'<input[^>]+type=["\']password["\']', re.I)
LOGIN_HINT = re.compile(r"(sign\s*in|log\s*in|password|verify\s*account|wallet)", re.I)

MAX_BODY = 384_000
MAX_REDIRECTS = 6
PROBE_TIMEOUT = 14.0


def _host_blocked(host: str | None) -> bool:
    if not host:
        return True
    try:
        ip = ipaddress.ip_address(host)
        return any(ip in n for n in BLOCKED_NETS)
    except ValueError:
        return False


def _scheme_ok(url: str) -> bool:
    return urlparse(url).scheme in ("http", "https")


async def probe_url(url: str) -> dict[str, Any]:
    """Fetch page metadata; never runs scripts. Blocks private/loopback targets."""
    if not _scheme_ok(url):
        return {"available": False, "status": "unsupported_scheme"}

    chain: list[str] = [url]
    reasons: list[str] = []
    risk = 0.0
    title = ""
    has_password_field = False
    final_url = url

    headers = {
        "User-Agent": "HemoShield-ThreatLens/1.0 (+local safety scan)",
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }

    try:
        async with httpx.AsyncClient(
            timeout=PROBE_TIMEOUT,
            follow_redirects=True,
            max_redirects=MAX_REDIRECTS,
        ) as client:
            current = url
            for _ in range(MAX_REDIRECTS + 1):
                parsed = urlparse(current)
                if _host_blocked(parsed.hostname):
                    return {"available": False, "status": "blocked_target", "error": "ssrf_guard"}
                r = await client.get(
                    current,
                    headers=headers,
                    follow_redirects=False,
                )
                if r.status_code in {301, 302, 303, 307, 308} and "location" in r.headers:
                    loc = r.headers["location"]
                    nxt = urljoin(current, loc)
                    if not _scheme_ok(nxt):
                        break
                    chain.append(nxt)
                    current = nxt
                    continue
                final_url = str(r.url)
                body = (r.text or "")[:MAX_BODY]
                m = TITLE_TAG.search(body)
                title = (m.group(1).strip() if m else "")[:200]
                has_password_field = bool(PASSWORD_INPUT.search(body))
                break
    except httpx.TooManyRedirects:
        reasons.append("redirect_loop")
        risk = max(risk, 0.45)
    except Exception as exc:
        return {"available": False, "status": "probe_failed", "error": str(exc)[:100]}

    init_host = (urlparse(url).hostname or "").lower()
    final_host = (urlparse(final_url).hostname or "").lower()
    if init_host and final_host and _registrable_domain(init_host) != _registrable_domain(final_host):
        reasons.append("cross_domain_redirect")
        risk = max(risk, 0.38)

    if len(chain) > 3:
        reasons.append("long_redirect_chain")
        risk = max(risk, 0.22)

    trusted_final = _host_trusted(final_host)
    if has_password_field and not trusted_final:
        reasons.append("password_form_untrusted_host")
        risk = max(risk, 0.52)

    if title and not trusted_final:
        if LOGIN_HINT.search(title):
            reasons.append("login_themed_title")
            risk = max(risk, 0.28)
        for brand in PROTECTED_BRANDS:
            if brand in title.lower():
                reg = _registrable_domain(final_host)
                if reg not in PROTECTED_BRANDS[brand]:
                    reasons.append(f"title_brand_mismatch_{brand}")
                    risk = max(risk, 0.62)
                    break

    brand_risk, brand_reasons = _brand_impersonation(final_host)
    if brand_risk:
        risk = max(risk, brand_risk)
        reasons.extend(brand_reasons)

    return {
        "available": True,
        "status": "ok",
        "final_url": final_url,
        "redirect_chain": chain,
        "page_title": title,
        "password_form": has_password_field,
        "risk_score": round(min(0.92, risk), 3),
        "reasons": reasons,
    }