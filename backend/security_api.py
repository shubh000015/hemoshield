from __future__ import annotations

import logging
import time
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

log = logging.getLogger("hemoshield.security")

from threat_lens import finalize_file_scan, scan_file_bytes, scan_qr_image, scan_url
from voice_guard import AUDIO_EXT, analyze_voice_file

router = APIRouter(tags=["security"])
VOICE_DIR = Path(__file__).resolve().parent / "uploads" / "voice"
VOICE_DIR.mkdir(parents=True, exist_ok=True)
SCAN_DIR = Path(__file__).resolve().parent / "uploads" / "threat"
SCAN_DIR.mkdir(parents=True, exist_ok=True)

MAX_AUDIO_MB = 24
MAX_FILE_MB = 32
MAX_IMAGE_MB = 8

MIME_EXT = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/aac": ".aac",
    "audio/flac": ".flac",
}


@router.post("/voice/analyze")
async def voice_analyze(file: UploadFile = File(...)):
    name = (file.filename or "recording.webm").strip() or "recording.webm"
    ext = Path(name).suffix.lower()
    if not ext and file.content_type:
        ext = MIME_EXT.get(file.content_type.split(";")[0].strip().lower(), "")
        if ext:
            name = f"{Path(name).stem or 'recording'}{ext}"
    if ext not in AUDIO_EXT:
        return JSONResponse(
            {"error": "unsupported_audio", "allowed": sorted(AUDIO_EXT), "filename": name, "content_type": file.content_type},
            status_code=400,
        )
    blob = await file.read()
    if len(blob) < 800:
        return JSONResponse({"error": "audio_too_short"}, status_code=400)
    if len(blob) > MAX_AUDIO_MB * 1024 * 1024:
        return JSONResponse({"error": "file_too_large"}, status_code=400)
    dest = VOICE_DIR / f"{int(time.time())}_{Path(name).name}"
    dest.write_bytes(blob)
    try:
        report = analyze_voice_file(dest)
    except Exception as exc:
        log.exception("voice_analyze_failed")
        return JSONResponse({"error": "analysis_failed", "detail": str(exc)[:300]}, status_code=500)
    report["filename"] = name
    return report


@router.post("/threat/url")
async def threat_url(url: str = Form(...)):
    try:
        return await scan_url(url)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@router.post("/threat/qr")
async def threat_qr(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    ext = Path(name).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        return JSONResponse({"error": "unsupported_image"}, status_code=400)
    blob = await file.read()
    if len(blob) > MAX_IMAGE_MB * 1024 * 1024:
        return JSONResponse({"error": "file_too_large"}, status_code=400)
    return await scan_qr_image(blob)


@router.post("/threat/file")
async def threat_file(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    blob = await file.read()
    if len(blob) > MAX_FILE_MB * 1024 * 1024:
        return JSONResponse({"error": "file_too_large"}, status_code=400)
    dest = SCAN_DIR / f"{int(time.time())}_{name}"
    dest.write_bytes(blob)
    partial = scan_file_bytes(blob, name)
    return await finalize_file_scan(partial)