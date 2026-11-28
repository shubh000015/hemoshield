from __future__ import annotations

import logging
import os

log = logging.getLogger("hemoshield.webhook")
WEBHOOK_URL = os.environ.get("HEMOSHIELD_WEBHOOK_URL", "")


async def notify_fail(session_id: str, report: dict) -> None:
    url = WEBHOOK_URL.strip()
    if not url or report.get("final_status") != "DEEPFAKE":
        return
    try:
        import httpx

        async with httpx.AsyncClient(timeout=5.0) as client:
            await client.post(url, json={"event": "verification_failed", "session_id": session_id, "report": report})
    except Exception:
        log.exception("webhook failed")