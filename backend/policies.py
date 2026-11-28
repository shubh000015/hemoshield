from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    name: str
    label: str
    require_texture: bool
    require_flash: bool
    require_pose: bool
    require_pulse: bool
    require_identity: bool
    check_duplicate_frames: bool
    deepfake_veto: bool
    texture_for_upload: bool

    def as_dict(self) -> dict:
        return {"name": self.name, "label": self.label}


POLICIES: dict[str, Policy] = {
    "demo": Policy("demo", "Demo (relaxed)", True, False, False, False, False, False, False, False),
    "kyc": Policy("kyc", "KYC strict", True, True, True, False, False, False, True, False),
    "proctor": Policy("proctor", "Exam proctor", True, False, True, False, True, False, True, False),
    "upload": Policy("upload", "Upload review", False, False, False, True, False, True, True, True),
}


def get_policy(name: str | None) -> Policy:
    key = (name or "kyc").lower().strip()
    return POLICIES.get(key, POLICIES["kyc"])