from __future__ import annotations

import math


class PoseChallenge:
    YAW_NEED = 0.12

    def __init__(self):
        self.reset()

    def reset(self) -> None:
        self.phase = "idle"
        self.target_yaw = 0.0
        self.baseline_yaw: float | None = None
        self.passed = False
        self.result: dict | None = None

    def start(self, direction: str) -> None:
        d = direction.lower().replace("turn_", "")
        self.phase = f"turn_{d}"
        self.target_yaw = -self.YAW_NEED if d == "left" else self.YAW_NEED
        self.baseline_yaw = None
        self.passed = False
        self.result = None

    def end(self) -> None:
        if self.phase != "idle" and not self.passed:
            self.result = {"passed": False, "reason": "pose_incomplete", "yaw_delta": 0.0}
        self.phase = "idle"

    def observe(self, yaw: float | None) -> None:
        if self.phase == "idle" or yaw is None:
            return
        if self.baseline_yaw is None:
            self.baseline_yaw = yaw
            return
        delta = yaw - self.baseline_yaw
        need = self.target_yaw
        ok = (need < 0 and delta <= need) or (need > 0 and delta >= need)
        if ok:
            self.passed = True
            self.result = {"passed": True, "reason": "pose_ok", "yaw_delta": round(delta, 3)}
            self.phase = "idle"

    def payload(self) -> dict:
        return {
            "phase": self.phase,
            "active": self.phase != "idle",
            "passed": self.passed,
            "result": self.result,
        }