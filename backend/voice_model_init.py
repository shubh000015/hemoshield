"""Ensure production-grade MFCC-GNB XtractNet weights exist at startup."""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger("hemoshield.voice_init")

ROOT = Path(__file__).resolve().parent
DATA_REPO = ROOT.parent / "external" / "DeepFake-Voice-Detection"
MODEL_PATH = ROOT / "models" / "voice_xtractnet.joblib"


def ensure_production_voice_model() -> None:
    from mfcc_gnb_xtractnet import load_bundle

    bundle = load_bundle()
    if bundle and bundle.meta.get("version", 0) >= 2 and bundle.meta.get("cv_accuracy_mean", 0) >= 0.85:
        return

    if DATA_REPO.is_dir() and (DATA_REPO / "Training_set").is_dir():
        try:
            from scripts.train_xtractnet_from_repo import train_from_data_root

            meta = train_from_data_root(DATA_REPO)
            log.info("xtractnet_trained cv_acc=%.3f", meta.get("cv_accuracy_mean", 0))
            return
        except Exception:
            log.exception("xtractnet_repo_train_failed")

    from xtractnet_bootstrap import bootstrap_and_save

    bootstrap_and_save()
    log.warning("xtractnet_using_bootstrap_only")