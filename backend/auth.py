from __future__ import annotations

import os
import time
from typing import Annotated

from fastapi import Header, HTTPException

JWT_SECRET = os.environ.get("HEMOSHIELD_JWT_SECRET", "hemoshield-dev-secret-change-in-prod")
API_KEYS = {k.strip() for k in os.environ.get("HEMOSHIELD_API_KEYS", "hemoshield-demo-key").split(",") if k.strip()}


def require_api_key(x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None) -> str:
    if not x_api_key or x_api_key not in API_KEYS:
        raise HTTPException(status_code=401, detail="invalid_api_key")
    return x_api_key


def issue_token(subject: str = "hemoshield", ttl_s: int = 3600) -> dict:
    try:
        import jwt

        exp = int(time.time()) + ttl_s
        tok = jwt.encode({"sub": subject, "exp": exp}, JWT_SECRET, algorithm="HS256")
        return {"token": tok, "expires_at": exp}
    except ImportError:
        return {"token": "jwt-unavailable", "expires_at": int(time.time()) + ttl_s}