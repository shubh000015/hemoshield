from __future__ import annotations

import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"
MODEL_PATH = Path(__file__).resolve().parent / "models" / "face_landmarker.task"

# (i, j, t) -> lm[i]*(1-t) + lm[j]*t. Forehead spans mid-brow-to-hairline, clear of fringe, brows and glasses;
# malar patches sit below the eyewear rim. Chosen on measured 3-zone coherence against ground-truth PPG.
FOREHEAD = [(109, 108, .5), (10, 151, .5), (338, 337, .5), (333, 333, 0), (334, 333, .3), (296, 299, .3),
            (336, 337, .3), (9, 151, .3), (107, 108, .3), (66, 69, .3), (105, 104, .3), (104, 104, 0)]
LEFT_CHEEK = [(i, i, 0) for i in (101, 36, 206, 207, 187, 147, 123, 50)]
RIGHT_CHEEK = [(i, i, 0) for i in (330, 266, 426, 427, 411, 376, 352, 280)]
RIGID = [10, 151, 9, 8, 168, 6, 197, 195, 5, 4, 1, 33, 263, 133, 362, 234, 454, 127, 356]

GREEN = (110, 231, 52)
CYAN = (235, 206, 34)
MIN_PX = 40
CLIP = 250


@dataclass
class ROIs:
    rgb: list = field(default_factory=lambda: [None, None, None])
    polys: list = field(default_factory=lambda: [None, None, None])
    found: bool = False
    motion: float = 0.0
    saturation: float = 0.0
    red: float = 0.0
    luma: float = 0.0
    box: np.ndarray | None = None
    face: tuple | None = None
    blink: float | None = None
    yaw: float | None = None

    @property
    def complete(self) -> bool:
        return self.found and all(v is not None for v in self.rgb)


def _ensure_model() -> Path:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists() or MODEL_PATH.stat().st_size < 1_000_000:
        urllib.request.urlretrieve(MODEL_URL, str(MODEL_PATH))
    return MODEL_PATH


def _rect_poly(x, y, w, h) -> np.ndarray:
    return np.array([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], dtype=np.int32)


def _sample(frame: np.ndarray, poly: np.ndarray):
    h, w = frame.shape[:2]
    x0, y0 = np.maximum(poly.min(0), 0)
    x1, y1 = np.minimum(poly.max(0) + 1, [w, h])
    if x1 - x0 < 3 or y1 - y0 < 3:
        return None, 0, 0
    crop = frame[y0:y1, x0:x1]
    mask = np.zeros(crop.shape[:2], np.uint8)
    cv2.fillConvexPoly(mask, poly - [x0, y0], 255)
    px = crop[mask > 0]
    if len(px) < MIN_PX:
        return None, 0, 0
    clipped = px.max(1) >= CLIP
    ycc = cv2.cvtColor(px.reshape(-1, 1, 3), cv2.COLOR_BGR2YCrCb).reshape(-1, 3).astype(np.float32)
    keep = ~clipped & (ycc[:, 0] > 25)
    if keep.sum() >= MIN_PX:
        chroma = ycc[keep, 1:]
        med = np.median(chroma, 0)
        mad = np.median(np.abs(chroma - med), 0) + 1.0
        keep[keep] = (np.abs(chroma - med) < 4 * mad).all(1)
    if keep.sum() < MIN_PX:
        return None, len(px), int(clipped.sum())
    return px[keep].mean(0)[::-1].astype(np.float64), len(px), int(clipped.sum())


class FaceTracker:
    def __init__(self):
        self.mode = "haar"
        self._lm = None
        self._ts = 0
        self._prev = None
        self._blink = None
        self._haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        try:
            import mediapipe as mp

            vision = mp.tasks.vision
            self._lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_path=str(_ensure_model())),
                running_mode=vision.RunningMode.VIDEO, num_faces=2, output_face_blendshapes=True,
                min_face_detection_confidence=0.5, min_face_presence_confidence=0.5, min_tracking_confidence=0.5))
            self._mp = mp
            self.mode = "landmarker"
        except Exception:
            self._lm = None

    def extract(self, frame: np.ndarray) -> ROIs:
        polys, pts = self._landmarks(frame) if self._lm is not None else self._haar_polys(frame)
        if polys is None:
            self._prev = None
            return ROIs()
        rois = ROIs(polys=polys, found=True, blink=self._blink)
        total = clipped = 0
        for k, poly in enumerate(polys):
            rois.rgb[k], n, c = _sample(frame, poly)
            total, clipped = total + n, clipped + c
        rois.saturation = clipped / total if total else 0.0
        valid = [v for v in rois.rgb if v is not None]
        if valid:
            m = np.mean(valid, 0)
            rois.red, rois.luma = float(m[0]), float(0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2])
        lo, hi = pts.min(0), pts.max(0)
        size = float((hi - lo).max())
        c = (lo + hi) / 2
        rois.box = np.array([c[0] - 0.75 * size, c[1] - 0.75 * size, 1.5 * size])
        rois.face = (float(lo[0]), float(lo[1]), float(max(hi[0] - lo[0], 1)), float(max(hi[1] - lo[1], 1)))
        if len(pts) > 454:
            nose, lc, rc = pts[1], pts[234], pts[454]
            mid = (lc + rc) * 0.5
            fw = max(float(np.linalg.norm(rc - lc)), 1.0)
            rois.yaw = float((nose[0] - mid[0]) / fw)
        rigid = pts[RIGID] if len(pts) > max(RIGID) else pts
        if self._prev is not None and len(self._prev) == len(rigid):
            rois.motion = float(np.median(np.linalg.norm(rigid - self._prev, axis=1)) / max(size, 1.0))
        self._prev = rigid
        return rois

    def _landmarks(self, frame):
        h, w = frame.shape[:2]
        self._ts += 33
        img = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=np.ascontiguousarray(frame[:, :, ::-1]))
        try:
            res = self._lm.detect_for_video(img, self._ts)
        except Exception:
            return None, None
        if not res.face_landmarks:
            return None, None
        faces = [np.array([[p.x * w, p.y * h] for p in f]) for f in res.face_landmarks]
        k = max(range(len(faces)), key=lambda i: np.ptp(faces[i][:, 0]) * np.ptp(faces[i][:, 1]))
        pts = faces[k]
        shapes = {c.category_name: c.score for c in res.face_blendshapes[k]} if res.face_blendshapes else {}
        self._blink = (shapes.get("eyeBlinkLeft", 0.0) + shapes.get("eyeBlinkRight", 0.0)) / 2 if shapes else None
        polys = [cv2.convexHull(np.array([pts[i] * (1 - t) + pts[j] * t for i, j, t in spec]).astype(np.int32)).reshape(-1, 2)
                 for spec in (FOREHEAD, LEFT_CHEEK, RIGHT_CHEEK)]
        return polys, pts

    def _haar_polys(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self._haar.detectMultiScale(gray, 1.15, 5, minSize=(80, 80))
        if len(faces) == 0:
            return None, None
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        polys = [_rect_poly(x + int(.3 * w), y + int(.08 * h), int(.4 * w), int(.15 * h)),
                 _rect_poly(x + int(.15 * w), y + int(.55 * h), int(.22 * w), int(.18 * h)),
                 _rect_poly(x + int(.63 * w), y + int(.55 * h), int(.22 * w), int(.18 * h))]
        pts = np.array([[x, y], [x + w, y], [x, y + h], [x + w, y + h], [x + w / 2, y + h / 2]], dtype=np.float64)
        return polys, pts

    @staticmethod
    def draw(frame: np.ndarray, rois: ROIs) -> np.ndarray:
        if not rois.found:
            return frame
        out = frame.copy()
        overlay = frame.copy()
        for poly, color in zip(rois.polys, (GREEN, CYAN, CYAN)):
            cv2.fillConvexPoly(overlay, poly, color)
        cv2.addWeighted(overlay, 0.26, out, 0.74, 0, out)
        for poly, color, label in zip(rois.polys, (GREEN, CYAN, CYAN), ("FH", "L", "R")):
            cv2.polylines(out, [poly], True, color, 1, cv2.LINE_AA)
            cx, cy = poly.mean(0).astype(int)
            cv2.putText(out, label, (int(cx) - 7, int(cy) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, color, 1, cv2.LINE_AA)
        return out

    @staticmethod
    def crop(frame: np.ndarray, box: np.ndarray, size: int) -> np.ndarray | None:
        h, w = frame.shape[:2]
        x0, y0, s = box.astype(int)
        x0, y0 = max(0, x0), max(0, y0)
        c = frame[y0:min(h, y0 + s), x0:min(w, x0 + s)]
        if c.shape[0] < 16 or c.shape[1] < 16:
            return None
        return cv2.resize(c, (size, size), interpolation=cv2.INTER_AREA)[:, :, ::-1]
