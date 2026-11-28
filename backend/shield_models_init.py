from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("hemoshield.shield")
MODELS = Path(__file__).resolve().parent / "models"
TRAIN = Path(__file__).resolve().parent / "scripts" / "train_shield_models.py"


def ensure_shield_models() -> None:
    need = [MODELS / "scamsense_rf.joblib", MODELS / "transaction_shield_rf.joblib"]
    if all(p.exists() and p.stat().st_size > 500 for p in need):
        return
    try:
        subprocess.run(
            [sys.executable, str(TRAIN)],
            check=True,
            cwd=str(TRAIN.parent.parent),
            capture_output=True,
            text=True,
            timeout=120,
        )
        log.info("shield_models_trained")
    except Exception:
        log.exception("shield_model_train_failed")