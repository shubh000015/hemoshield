from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass
class SessionAudit:
    session_id: str
    policy: str
    live_source: bool
    started_at: float = field(default_factory=time.time)
    events: list = field(default_factory=list)
    samples: list = field(default_factory=list)

    @classmethod
    def new(cls, policy: str, live: bool) -> SessionAudit:
        return cls(str(uuid.uuid4()), policy, live)

    def log(self, kind: str, payload: dict) -> None:
        self.events.append({"t": round(time.time() - self.started_at, 3), "kind": kind, **payload})

    def sample(self, payload: dict, every: int = 5) -> None:
        if not self.samples or len(self.samples) % every == 0:
            self.samples.append({"t": round(time.time() - self.started_at, 3), **payload})

    def report(self) -> dict:
        last = self.samples[-1] if self.samples else {}
        verdict = last.get("verdict", {})
        return {
            "session_id": self.session_id,
            "policy": self.policy,
            "live_source": self.live_source,
            "duration_s": round(time.time() - self.started_at, 2),
            "final_status": verdict.get("status"),
            "final_reason": verdict.get("reason"),
            "confidence": verdict.get("confidence"),
            "event_count": len(self.events),
            "events": self.events[-200:],
            "samples": self.samples[-120:],
        }