from __future__ import annotations

import time
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import JSONResponse

from auth import issue_token, require_api_key
from policies import POLICIES, get_policy
from session import SessionAudit

router = APIRouter(prefix="/verify", tags=["verify"])
_sessions: dict[str, SessionAudit] = {}


@router.get("/policies")
def list_policies():
    return {k: v.as_dict() for k, v in POLICIES.items()}


@router.post("/token")
def create_token(_: str = Depends(require_api_key)):
    return issue_token()


@router.post("/start")
def start_verify(policy: str = "kyc", live: bool = True, _: str = Depends(require_api_key)):
    p = get_policy(policy)
    s = SessionAudit.new(p.name, live)
    _sessions[s.session_id] = s
    return {"session_id": s.session_id, "policy": p.as_dict(), "ws_hint": f"/ws/stream?policy={p.name}"}


@router.post("/finish")
async def finish_verify(session_id: str, _: str = Depends(require_api_key)):
    s = _sessions.pop(session_id, None)
    if not s:
        return JSONResponse({"error": "unknown_session"}, status_code=404)
    report = s.report()
    from webhooks import notify_fail

    await notify_fail(session_id, report)
    return report


@router.get("/report/{session_id}")
def get_report(session_id: str, _: str = Depends(require_api_key)):
    s = _sessions.get(session_id)
    if not s:
        return JSONResponse({"error": "unknown_session"}, status_code=404)
    return s.report()


@router.post("/upload")
async def verify_upload(file: UploadFile = File(...), policy: str = "upload", _: str = Depends(require_api_key)):
    from pathlib import Path as P

    upload_dir = P(__file__).resolve().parent / "uploads"
    upload_dir.mkdir(exist_ok=True)
    allowed = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v"}

    name = Path(file.filename or "").name
    if Path(name).suffix.lower() not in allowed:
        return JSONResponse({"error": "unsupported_format"}, status_code=400)
    dest = upload_dir / f"{int(time.time())}_{name}"
    dest.write_bytes(await file.read())
    s = SessionAudit.new(get_policy(policy).name, False)
    _sessions[s.session_id] = s
    return {"session_id": s.session_id, "path": str(dest), "policy": get_policy(policy).as_dict()}