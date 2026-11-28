from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    from slowapi import Limiter, _rate_limit_exceeded_handler
    from slowapi.errors import RateLimitExceeded
    from slowapi.util import get_remote_address

    _limiter = Limiter(key_func=get_remote_address)
except ImportError:
    _limiter = None

from policies import get_policy
from pipeline import Registry
from session import SessionAudit
from extension_api import router as extension_router
from security_api import router as security_router
from verify_api import _sessions, router as verify_router
from shield_models_init import ensure_shield_models
from voice_model_init import ensure_production_voice_model

log = logging.getLogger("hemoshield")
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
DEMO_DIR = Path(__file__).resolve().parent / "demo_assets"
UPLOAD_DIR.mkdir(exist_ok=True)
DEMO_DIR.mkdir(exist_ok=True)
ALLOWED_EXT = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}

app = FastAPI(title="HemoShield")
if _limiter:
    app.state.limiter = _limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(verify_router)
app.include_router(security_router)
app.include_router(extension_router)
registry = Registry()


@app.on_event("startup")
def _startup_voice_model():
    try:
        ensure_production_voice_model()
    except Exception:
        log.exception("voice_model_init_failed")
    try:
        ensure_shield_models()
    except Exception:
        log.exception("shield_models_init_failed")


def _resolve_source(raw: str | None):
    if not raw or raw in {"0", "webcam", "live"}:
        return None, True
    p = Path(raw)
    if not p.is_file():
        p = UPLOAD_DIR / Path(raw).name
        if not p.is_file():
            p = DEMO_DIR / Path(raw).name
    ok = p.is_file() and p.suffix.lower() in ALLOWED_EXT
    return (p if ok else None), ok


@app.get("/health")
def health():
    from threat_lens import abuse_ch_intel_configured
    from url_reputation import reputation_sources_configured

    return {
        "ok": True,
        "service": "hemoshield",
        "modules": ["liveness", "voice_guard", "threat_lens", "browser_extension"],
        "threat_intel": {
            "abuse_ch": abuse_ch_intel_configured(),
            "sources": reputation_sources_configured(),
        },
    }


@app.get("/demo/scenarios")
def demo_scenarios():
    assets = []
    for p in DEMO_DIR.iterdir():
        if p.suffix.lower() in ALLOWED_EXT or p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            assets.append({"name": p.name, "path": str(p)})
    return {
        "scenarios": [
            {"id": "live", "title": "Real face (webcam)", "mode": "live", "policy": "kyc"},
            {"id": "phone", "title": "Phone replay (hold device to camera)", "mode": "live", "policy": "kyc"},
            {"id": "upload_real", "title": "Uploaded interview clip", "mode": "file", "policy": "upload"},
            {"id": "upload_fake", "title": "Uploaded replay / deepfake file", "mode": "file", "policy": "upload"},
        ],
        "assets": assets,
    }


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in ALLOWED_EXT:
        return JSONResponse({"error": "unsupported_format"}, status_code=400)
    dest = UPLOAD_DIR / f"{int(time.time())}_{name}"
    dest.write_bytes(await file.read())
    return {"path": str(dest), "name": name}


@app.websocket("/ws/stream")
async def stream(ws: WebSocket):
    await ws.accept()
    qp = ws.query_params
    path, valid = _resolve_source(qp.get("source"))
    if not valid:
        await ws.send_json({"error": "invalid_source"})
        await ws.close()
        return
    policy = get_policy(qp.get("policy") or "kyc")
    session = None
    sid = qp.get("session_id")
    if sid and sid in _sessions:
        session = _sessions[sid]
    elif not path:
        session = SessionAudit.new(policy.name, True)
        _sessions[session.session_id] = session
    try:
        pipe = await asyncio.to_thread(registry.acquire, path, policy, session)
    except Exception as exc:
        await ws.send_json({"error": str(exc) or "capture_failed"})
        await ws.close()
        return

    incoming = asyncio.create_task(ws.receive())
    seen = -1
    try:
        while True:
            if incoming.done():
                msg = incoming.result()
                if msg.get("type") == "websocket.disconnect":
                    break
                if msg.get("text"):
                    try:
                        pipe.command(json.loads(msg["text"]))
                    except (ValueError, AttributeError):
                        pass
                incoming = asyncio.create_task(ws.receive())
            if pipe.seq != seen and pipe.latest is not None:
                seen = pipe.seq
                await ws.send_text(json.dumps(pipe.latest))
            await asyncio.sleep(0.01)
    except (WebSocketDisconnect, RuntimeError):
        pass
    except Exception:
        log.exception("stream failed")
    finally:
        incoming.cancel()
        await asyncio.to_thread(registry.release, pipe)
        try:
            await ws.close()
        except Exception:
            pass