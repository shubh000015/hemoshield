"""Decode uploaded/live audio to mono 16 kHz float32 (incl. WebM from browser recorders)."""

from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path

import numpy as np

log = logging.getLogger("hemoshield.audio")

try:
    import librosa
except ImportError:
    librosa = None

FFMPEG_EXTS = {".webm", ".ogg", ".opus", ".m4a", ".mp4", ".aac", ".mp3"}


def _ffmpeg_binary() -> str | None:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    import shutil

    return shutil.which("ffmpeg")


def _decode_with_ffmpeg(path: Path, sr: int) -> np.ndarray:
    ffmpeg = _ffmpeg_binary()
    if not ffmpeg:
        raise RuntimeError("ffmpeg_required_for_webm")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        out = Path(tmp.name)
    try:
        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(path),
            "-ar",
            str(sr),
            "-ac",
            "1",
            "-vn",
            str(out),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg_decode_failed:{proc.stderr[-200:]}")
        if librosa is None:
            raise RuntimeError("librosa_not_installed")
        y, _ = librosa.load(out, sr=sr, mono=True)
        return y.astype(np.float32)
    finally:
        try:
            out.unlink(missing_ok=True)
        except OSError:
            pass


def load_mono_16k(path: Path, target_sr: int = 16_000) -> tuple[np.ndarray, int]:
    if librosa is None:
        raise RuntimeError("librosa_not_installed")
    ext = path.suffix.lower()
    try:
        y, sr = librosa.load(str(path), sr=target_sr, mono=True)
    except Exception as primary:
        if ext not in FFMPEG_EXTS:
            raise primary
        log.info("librosa_fallback_ffmpeg path=%s", path.name)
        y = _decode_with_ffmpeg(path, target_sr)
        sr = target_sr
    if y.size < int(0.35 * sr):
        raise ValueError("audio_too_short")
    peak = float(np.max(np.abs(y)))
    if peak > 1e-6:
        y = (y / peak).astype(np.float32)
    return y, sr