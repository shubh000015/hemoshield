from __future__ import annotations

import base64
import threading
import time

import cv2

from antispoof import SpoofWorker
from camera import LiveCamera, VideoFile
from challenges import PoseChallenge
from deepfake import DeepfakeWorker
from fusion import Fusion
from identity import IdentityLock
from neural import IMG, NeuralWorker
from policies import Policy, get_policy
from rppg_engine import MOTION_GATE, RPPGEngine, spectrum
from session import SessionAudit
from temporal import DuplicateFrameDetector
from tracker import FaceTracker

SEND_FPS = 25.0


def _jpeg(frame) -> str:
    h, w = frame.shape[:2]
    if w > 720:
        frame = cv2.resize(frame, (720, int(h * 720 / w)))
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 72])
    return base64.b64encode(buf.tobytes()).decode("ascii") if ok else ""


class Pipeline:
    def __init__(self, source, policy: Policy | None = None, session: SessionAudit | None = None):
        self.source = source
        self.policy = policy or get_policy("kyc")
        self.session = session
        self.tracker = FaceTracker()
        self.engine = RPPGEngine()
        self.neural = NeuralWorker(spectrum)
        self.spoof = SpoofWorker()
        self.deepfake = DeepfakeWorker()
        self.pose = PoseChallenge()
        self.identity = IdentityLock()
        self.dup = DuplicateFrameDetector()
        self.fusion = Fusion(source.is_live, self.policy)
        self.latest: dict | None = None
        self.seq = 0
        self.error: str | None = None
        self.refs = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def command(self, msg: dict) -> None:
        kind = msg.get("type")
        with self._lock:
            if kind == "challenge":
                ph = str(msg.get("phase", "")).lower()
                if ph.startswith("turn_"):
                    if ph == "end":
                        self.pose.end()
                    else:
                        self.pose.start(ph)
                else:
                    self.engine.challenge.set_phase(ph, self._now)
            elif kind == "enroll":
                self._enroll_pending = True
            elif kind == "policy":
                self.policy = get_policy(str(msg.get("name", "kyc")))
                self.fusion.set_policy(self.policy)

    def stop(self) -> None:
        self._stop.set()
        self.neural.stop()
        self.spoof.stop()
        self.deepfake.stop()
        self._thread.join(timeout=2)
        self.source.release()

    def _run(self) -> None:
        self._now = 0.0
        self._enroll_pending = False
        last_send, credit = time.perf_counter(), 1.0
        last_status = None
        while not self._stop.is_set():
            ok, frame, t = self.source.read()
            if not ok:
                if self.source.is_live:
                    time.sleep(0.02)
                else:
                    self.engine.reset("LOOP_RESTART")
                    self.neural.reset()
                    self.fusion.reset()
                    self.dup.reset()
                continue
            self._now = t
            rois = self.tracker.extract(frame)
            if not self.source.is_live:
                self.dup.push(frame)
            if self.source.tune(rois, frame):
                self.engine.reset("EXPOSURE_TUNING")
                self.neural.reset()
            if rois.found:
                self.spoof.push(frame, rois.face)
                self.pose.observe(rois.yaw)
            crop_face = None
            if rois.box is not None:
                crop_face = frame[
                    max(0, int(rois.box[1])) : int(rois.box[1] + rois.box[2]),
                    max(0, int(rois.box[0])) : int(rois.box[0] + rois.box[2]),
                ]
            if crop_face is not None and crop_face.size:
                self.deepfake.push(crop_face)
            if self._enroll_pending and crop_face is not None and crop_face.size:
                if self.identity.enroll(crop_face):
                    self._enroll_pending = False
                    if self.session:
                        self.session.log("enroll", {"ok": True})
            ident = self.identity.check(crop_face) if crop_face is not None and crop_face.size else {"enrolled": False, "ok": True}
            with self._lock:
                self.engine.push(t, rois)
                metrics = self.engine.analyze()
            challenge = metrics.get("challenge") or self.engine.challenge.payload()
            verdict = self.fusion.update(
                t,
                rois,
                self.spoof.result,
                metrics["status"],
                challenge=challenge,
                pose=self.pose.payload(),
                frozen=self.dup.frozen() if self.policy.check_duplicate_frames else False,
                deepfake=self.deepfake.result if self.policy.deepfake_veto else None,
                identity=ident if self.policy.require_identity else None,
            )
            ok_face = rois.complete and self.engine.motion <= MOTION_GATE
            self.neural.push(t, self.tracker.crop(frame, rois.box, IMG) if ok_face else None)
            wall = time.perf_counter()
            credit = min(2.0, credit + (wall - last_send) * SEND_FPS)
            last_send = wall
            if credit < 1.0:
                continue
            credit -= 1.0
            nn = self.neural.result
            payload = {
                **metrics,
                "frame": _jpeg(self.tracker.draw(frame, rois)),
                "source": "live" if self.source.is_live else "file",
                "tracker": self.tracker.mode,
                "face_detected": rois.found,
                "verdict": verdict,
                "antispoof": {k: v for k, v in self.spoof.result.items() if k != "seq"},
                "deepfake": {k: v for k, v in self.deepfake.result.items() if k != "seq"},
                "pose": self.pose.payload(),
                "identity": ident,
                "duplicate_score": round(self.dup.score, 3) if not self.source.is_live else None,
                "quality": {
                    "motion": round(self.engine.motion, 3),
                    "motion_gate": MOTION_GATE,
                    "saturation": round(rois.saturation, 3),
                    "luma": round(rois.luma, 1),
                    **self.source.info(),
                },
                "neural": {**nn, "agrees": bool(nn["bpm"] and metrics["bpm"] and abs(nn["bpm"] - metrics["bpm"]) <= 8)},
                "session_id": self.session.session_id if self.session else None,
            }
            self.latest = payload
            self.seq += 1
            if self.session:
                if verdict.get("status") != last_status:
                    self.session.log("verdict", {"status": verdict.get("status"), "reason": verdict.get("reason")})
                    last_status = verdict.get("status")
                self.session.sample({"verdict": verdict, "bpm": metrics.get("bpm"), "snr": metrics.get("snr")})


class Registry:
    def __init__(self):
        self._lock = threading.Lock()
        self._live: Pipeline | None = None

    def acquire(self, path=None, policy: Policy | None = None, session: SessionAudit | None = None) -> Pipeline:
        if path is not None:
            p = Pipeline(VideoFile(path), policy or get_policy("upload"), session)
            p.refs = 1
            return p
        with self._lock:
            if self._live is None:
                cam = LiveCamera(0)
                if not cam.opened():
                    cam.release()
                    raise RuntimeError("capture_failed")
                self._live = Pipeline(cam, policy or get_policy("kyc"), session)
            else:
                if policy:
                    self._live.policy = policy
                    self._live.fusion.set_policy(policy)
                if session:
                    self._live.session = session
            self._live.refs += 1
            return self._live

    def release(self, p: Pipeline) -> None:
        with self._lock:
            p.refs -= 1
            if p.refs > 0:
                return
            if p is self._live:
                self._live = None
        p.stop()