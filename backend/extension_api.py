from __future__ import annotations

import json
import logging

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from call_guard import analyze_call_frame
from scamsense import analyze_scamsense
from transaction_shield import analyze_transaction

log = logging.getLogger("hemoshield.extension")
router = APIRouter(prefix="/extension", tags=["extension"])
MAX_FRAME = 2 * 1024 * 1024


@router.get("/health")
def extension_health():
    from pathlib import Path

    models = Path(__file__).resolve().parent / "models"
    return {
        "ok": True,
        "modules": ["call_guard", "transaction_shield", "scamsense"],
        "models": {
            "scamsense": (models / "scamsense_rf.joblib").exists(),
            "transaction_shield": (models / "transaction_shield_rf.joblib").exists(),
        },
    }


@router.post("/call/frame")
async def extension_call_frame(file: UploadFile = File(...)):
    blob = await file.read()
    if len(blob) > MAX_FRAME:
        return JSONResponse({"error": "frame_too_large"}, status_code=400)
    try:
        return analyze_call_frame(blob)
    except Exception as exc:
        log.exception("call_frame_failed")
        return JSONResponse({"error": "analysis_failed", "detail": str(exc)[:200]}, status_code=500)


@router.post("/shield/scan")
async def extension_shield_scan(
    page_url: str = Form(""),
    visible_text: str = Form(""),
    dom_json: str = Form("{}"),
):
    try:
        dom = json.loads(dom_json) if dom_json else {}
    except json.JSONDecodeError:
        dom = {}

    scamsense = analyze_scamsense(visible_text, dom)
    transaction = analyze_transaction(visible_text, dom, page_url)

    overall = max(scamsense.get("risk_score", 0), transaction.get("risk_score", 0))
    if transaction.get("status") == "BLOCK_ADVICE" or scamsense.get("status") == "HIGH":
        verdict = "FRAUDULENT_LIKELY"
    elif overall >= 0.42:
        verdict = "SUSPICIOUS"
    else:
        verdict = "OK"

    return {
        "verdict": verdict,
        "overall_risk": round(overall, 3),
        "scamsense": scamsense,
        "transaction_shield": transaction,
        "page_url": page_url,
    }