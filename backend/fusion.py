from __future__ import annotations

from collections import deque

import numpy as np

from policies import Policy, get_policy

LIVE_GATE = 0.75
SPOOF_GATE = 0.40
TEXTURE_WINDOW_S = 2.0
TEXTURE_MIN = 5
PULSE_WINDOW_S = 10.0
FACE_LOSS_S = 1.0
HOLD_S = 1.5
BLINK_CLOSED, BLINK_OPEN = 0.5, 0.25
DF_VETO = 0.35


class Fusion:
    def __init__(self, live_source: bool, policy: Policy | None = None):
        self.live_source = live_source
        self.policy = policy or get_policy("kyc")
        self.reset()

    def set_policy(self, policy: Policy) -> None:
        self.policy = policy

    def reset(self) -> None:
        self.texture: deque = deque()
        self.pulse: deque = deque()
        self.blinks: deque = deque()
        self._closed = False
        self._last_face = None
        self.status, self.reason = "ANALYZING", "SCANNING"
        self._pending = (None, 0.0)
        self._seq = None
        self._flash_passed = False
        self._pose_passed = False

    def note_flash(self, challenge: dict) -> None:
        r = challenge.get("result")
        if r and r.get("passed"):
            self._flash_passed = True

    def note_pose(self, pose: dict) -> None:
        if pose.get("passed") or (pose.get("result") or {}).get("passed"):
            self._pose_passed = True

    def update(
        self,
        t: float,
        rois,
        spoof: dict,
        rppg_status: str,
        *,
        challenge: dict | None = None,
        pose: dict | None = None,
        frozen: bool = False,
        deepfake: dict | None = None,
        identity: dict | None = None,
    ) -> dict:
        if challenge:
            self.note_flash(challenge)
        if pose:
            self.note_pose(pose)

        if rois.found:
            self._last_face = t
        elif self._last_face is None or t - self._last_face > FACE_LOSS_S:
            self.reset()
            self.status, self.reason = "NO_FACE", "NO_FACE"
            return self.payload()

        if spoof.get("live") is not None and spoof.get("seq") != self._seq:
            self._seq = spoof["seq"]
            if rois.found:
                self.texture.append((t, spoof["live"]))
        while self.texture and t - self.texture[0][0] > TEXTURE_WINDOW_S:
            self.texture.popleft()
        if rppg_status != "CALIBRATING":
            self.pulse.append((t, rppg_status == "VERIFIED_HUMAN"))
        while self.pulse and t - self.pulse[0][0] > PULSE_WINDOW_S:
            self.pulse.popleft()
        if rois.blink is not None:
            if not self._closed and rois.blink > BLINK_CLOSED:
                self._closed = True
            elif self._closed and rois.blink < BLINK_OPEN:
                self._closed = False
                self.blinks.append(t)
        while self.blinks and t - self.blinks[0] > 60.0:
            self.blinks.popleft()

        self._commit(*self._decide(rppg_status, frozen, deepfake, identity), t)
        return self.payload()

    @property
    def liveness(self) -> float | None:
        if len(self.texture) < TEXTURE_MIN:
            return None
        scores = [s for _, s in self.texture]
        return float(np.median(scores))

    @property
    def pulse_frac(self) -> float:
        return float(np.mean([v for _, v in self.pulse])) if self.pulse else 0.0

    def _texture_ok(self) -> bool:
        live = self.liveness
        return live is not None and live >= LIVE_GATE

    def _decide(self, rppg_status: str, frozen: bool, deepfake: dict | None, identity: dict | None) -> tuple[str, str]:
        p = self.policy
        live = self.liveness

        if p.deepfake_veto and deepfake and deepfake.get("real") is not None and deepfake["real"] < DF_VETO:
            return "DEEPFAKE", "SYNTHETIC_FACE"

        if p.check_duplicate_frames and frozen:
            return "DEEPFAKE", "FROZEN_REPLAY"

        if identity and identity.get("enrolled") and not identity.get("ok", True):
            return "DEEPFAKE", "IDENTITY_DRIFT"

        if live is not None and live < SPOOF_GATE and (p.require_texture or p.texture_for_upload):
            return "DEEPFAKE", "SPOOF_TEXTURE"

        use_texture = self.live_source or p.texture_for_upload
        if use_texture and p.require_texture and self._texture_ok():
            reason = "LIVE_TEXTURE"
            if self.pulse_frac > 0.3:
                reason = "LIVE_TEXTURE_PULSE"
            if self.live_source:
                if p.require_flash and not self._flash_passed:
                    return "ANALYZING", "FLASH_REQUIRED"
                if p.require_pose and not self._pose_passed:
                    return "ANALYZING", "POSE_REQUIRED"
                return "AUTHENTIC", reason
            if p.require_pulse and rppg_status != "VERIFIED_HUMAN":
                if rppg_status == "CALIBRATING":
                    return "ANALYZING", "PULSE_LOCK"
                return "DEEPFAKE", "NO_PULSE"
            return "AUTHENTIC", reason

        if not self.live_source or not p.require_texture:
            if rppg_status == "CALIBRATING":
                return "ANALYZING", "PULSE_LOCK"
            if rppg_status == "SYNTHETIC_NO_PULSE" and p.require_pulse:
                return "DEEPFAKE", "NO_PULSE"
            if rppg_status == "VERIFIED_HUMAN" and p.require_pulse:
                return "AUTHENTIC", "PULSE_COHERENT"
            if use_texture and live is not None and live >= LIVE_GATE:
                return "AUTHENTIC", "PULSE_COHERENT"

        if self.live_source and live is not None:
            if live >= LIVE_GATE * 0.9 and not p.require_flash:
                return "AUTHENTIC", "LIVE_TEXTURE"
            return "ANALYZING", "AMBIGUOUS_TEXTURE"

        return "ANALYZING", "PULSE_LOCK" if rppg_status == "CALIBRATING" else "AMBIGUOUS_TEXTURE"

    def _commit(self, status: str, reason: str, t: float) -> None:
        undecided = self.status == "NO_FACE" or (self.status == "ANALYZING" and status != "ANALYZING")
        if status == self.status or undecided:
            self.status, self.reason, self._pending = status, reason, (None, 0.0)
        elif self._pending[0] != status:
            self._pending = (status, t)
        elif t - self._pending[1] >= HOLD_S:
            self.status, self.reason, self._pending = status, reason, (None, 0.0)

    def payload(self) -> dict:
        live, pulse = self.liveness, self.pulse_frac
        if self.status == "AUTHENTIC":
            conf = (live if live is not None else 0.8) * (0.85 + 0.1 * min(1.0, pulse / 0.5) + 0.05 * bool(self.blinks))
            if self._flash_passed:
                conf = min(0.99, conf + 0.05)
            if self._pose_passed:
                conf = min(0.99, conf + 0.03)
        elif self.status == "DEEPFAKE":
            conf = 1 - live if self.reason == "SPOOF_TEXTURE" and live is not None else 0.6 + 0.4 * (1 - pulse)
        else:
            conf = 0.0
        return {
            "status": self.status,
            "reason": self.reason,
            "confidence": round(float(min(conf, 0.99)), 3),
            "liveness": None if live is None else round(live, 3),
            "pulse": round(pulse, 2),
            "blinks": len(self.blinks),
            "live_source": self.live_source,
            "policy": self.policy.as_dict(),
            "flash_ok": self._flash_passed,
            "pose_ok": self._pose_passed,
        }