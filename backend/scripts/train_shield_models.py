"""Train ScamSense + Transaction Shield RandomForest models (TF-IDF + numeric features)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import FunctionTransformer

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

SCAM_SAMPLES = [
    "URGENT: Your account will be suspended in 2 hours. Wire transfer immediately to avoid legal action.",
    "IRS final notice. Pay with gift cards now. Do not tell your bank this is a government matter.",
    "Microsoft support detected virus. Call now within 30 minutes or lose access.",
    "Family emergency in hospital send bitcoin to this wallet immediately trust me only way.",
    "Updated bank details for invoice please pay to this new account instead beneficiary changed.",
    "Your PayPal is locked verify card within 1 hour send funds western union confidential.",
    "Police warrant issued wire now keep this secret final notice act fast.",
]
BENIGN_SAMPLES = [
    "Quarterly newsletter about product updates and team blog posts.",
    "Meeting notes from engineering sync schedule for next Tuesday afternoon.",
    "Documentation for Python logging module configuration examples.",
    "Your order has shipped tracking number will arrive in three business days.",
    "University lecture slides about linear algebra homework due next week.",
    "Recipe for lentil soup serves four people prep time twenty minutes.",
    "GitHub pull request merged thanks for the code review comments.",
]

FRAUD_TX_SAMPLES = [
    "Confirm wire transfer new beneficiary account IBAN updated payment details due today urgent.",
    "Enter card number CVV routing number verify payment western union bitcoin wallet send funds.",
    "Change of banking details pay invoice to different account swift code required immediately.",
]
SAFE_TX_SAMPLES = [
    "Shopping cart checkout visa mastercard shipping address standard ecommerce checkout.",
    "Monthly subscription renewal billed to card on file manage payment methods settings.",
    "Donation receipt thank you nonprofit annual report download pdf.",
    "Free tier upgrade compare plans features documentation pricing page.",
]


def _train_scamsense(out: Path) -> None:
    texts = SCAM_SAMPLES + BENIGN_SAMPLES
    y = np.array([1] * len(SCAM_SAMPLES) + [0] * len(BENIGN_SAMPLES))
    vec = TfidfVectorizer(max_features=400, ngram_range=(1, 2), min_df=1)
    X = vec.fit_transform(texts)
    clf = RandomForestClassifier(n_estimators=120, max_depth=8, random_state=42)
    clf.fit(X, y)
    joblib.dump({"vectorizer": vec, "model": clf, "kind": "scamsense"}, out)


def _train_transaction(out: Path) -> None:
    texts = FRAUD_TX_SAMPLES + SAFE_TX_SAMPLES
    y = np.array([1] * len(FRAUD_TX_SAMPLES) + [0] * len(SAFE_TX_SAMPLES))
    vec = TfidfVectorizer(max_features=256, ngram_range=(1, 2), min_df=1)
    X = vec.fit_transform(texts)
    clf = RandomForestClassifier(n_estimators=100, max_depth=6, random_state=7)
    clf.fit(X, y)
    joblib.dump({"vectorizer": vec, "model": clf, "kind": "transaction"}, out)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", type=Path, default=MODELS)
    args = p.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    _train_scamsense(args.out_dir / "scamsense_rf.joblib")
    _train_transaction(args.out_dir / "transaction_shield_rf.joblib")
    print(json.dumps({"ok": True, "dir": str(args.out_dir)}))


if __name__ == "__main__":
    main()