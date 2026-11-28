"""Train MFCC-GNB XtractNet on SarthakAgase DeepFake-Voice-Detection clips."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mfcc_gnb_xtractnet import extract_mfcc_vector, save_bundle, train_xtractnet_from_arrays

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg"}


def _augments(y, sr):
    import librosa

    outs = [y]
    for noise in (0.002, 0.008, 0.015):
        outs.append(y + noise * np.random.randn(y.size).astype(np.float32))
    outs.append(librosa.effects.pitch_shift(y, sr=sr, n_steps=0.5))
    outs.append(librosa.effects.pitch_shift(y, sr=sr, n_steps=-0.5))
    outs.append(librosa.effects.time_stretch(y, rate=1.04))
    outs.append(librosa.effects.time_stretch(y, rate=0.96))
    return outs


def _collect(root: Path, label: int, cap: int, augment: bool) -> tuple[list, list]:
    import librosa

    feats, labels = [], []
    if not root.is_dir():
        return feats, labels
    paths = [p for p in sorted(root.rglob("*")) if p.suffix.lower() in AUDIO_EXT]
    for path in paths:
        if len(feats) >= cap and not augment:
            break
        try:
            y, sr = librosa.load(path, sr=16_000, mono=True, duration=15.0)
            if y.size < 8_000:
                continue
            peak = max(float(np.max(np.abs(y))), 1e-6)
            y = (y / peak).astype(np.float32)
            samples = _augments(y, sr) if augment and label == 0 else [y]
            for clip in samples:
                feats.append(extract_mfcc_vector(clip, sr))
                labels.append(label)
                if not augment and len(feats) >= cap:
                    break
        except Exception:
            continue
    return feats, labels


def _cv_score(X, y, k=5):
    from sklearn.model_selection import StratifiedKFold
    from sklearn.metrics import accuracy_score
    from mfcc_gnb_xtractnet import train_xtractnet_from_arrays

    skf = StratifiedKFold(n_splits=min(k, len(np.unique(y))), shuffle=True, random_state=42)
    accs = []
    for train_i, test_i in skf.split(X, y):
        bundle = train_xtractnet_from_arrays(X[train_i], y[train_i])
        preds = []
        for row in X[test_i]:
            # quick predict via bundle internals
            xs = bundle.scaler.transform(row.reshape(1, -1))[0]
            from mfcc_gnb_xtractnet import _gnb_refine_features, _nonnegative_projection

            refined = _gnb_refine_features(xs, bundle.gnb_refine)
            w = bundle.nmf.transform(_nonnegative_projection(xs).reshape(1, -1))
            feat = np.hstack([refined.reshape(1, -1), w])
            preds.append(int(np.argmax(bundle.gnb_classifier.predict_proba(feat)[0])))
        accs.append(accuracy_score(y[test_i], preds))
    return float(np.mean(accs)), float(np.std(accs))


def train_from_data_root(data: Path, cap: int = 500) -> dict:
    train = data / "Training_set"
    test = data / "Testing_set"
    real_feats, real_labels = _collect(train / "Original", 0, cap, augment=True)
    fake_feats, fake_labels = _collect(train / "Cloned", 1, cap, augment=False)
    if test.is_dir():
        r2, l2 = _collect(test / "Original", 0, cap, augment=True)
        f2, l2f = _collect(test / "Cloned", 1, cap, augment=False)
        real_feats.extend(r2)
        real_labels.extend(l2)
        fake_feats.extend(f2)
        fake_labels.extend(l2f)
    if len(real_feats) < 8 or len(fake_feats) < 8:
        raise RuntimeError("insufficient_training_audio")
    X = np.vstack(real_feats + fake_feats)
    y = np.array(real_labels + fake_labels, dtype=np.int64)
    mean_acc, std_acc = _cv_score(X, y)
    bundle = train_xtractnet_from_arrays(X, y)
    bundle.meta.update(
        {
            "source": "SarthakAgase/DeepFake-Voice-Detection",
            "version": 2,
            "samples": int(len(y)),
            "cv_accuracy_mean": round(mean_acc, 4),
            "cv_accuracy_std": round(std_acc, 4),
            "real_clips": len(real_feats),
            "fake_clips": len(fake_feats),
        }
    )
    save_bundle(bundle)
    return bundle.meta


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--cap", type=int, default=500)
    args = p.parse_args()
    meta = train_from_data_root(Path(args.data), args.cap)
    print("trained", meta)


if __name__ == "__main__":
    main()