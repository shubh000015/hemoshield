# HemoShield

Physiological liveness (rPPG + PAD), **VoiceGuard** (MFCC-GNB XtractNet), and **Threat Lens** (URL / QR / file intel) in one stack.

## Quick start (Windows)

```powershell
# 1) Backend
cd backend
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn main:app --host 127.0.0.1 --port 8000

# 2) Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173/**

| Route | Product |
|-------|---------|
| `/` | Landing (Stitch botanical hero) |
| `/verify` | Face liveness workstation |
| `/voice` | VoiceGuard — upload or record audio |
| `/threat` | Threat Lens — links, QR, files |
| `extension/` | Browser extension — Meet/Zoom CallGuard + Transaction Shield + ScamSense |

## VoiceGuard model

On first backend start, HemoShield trains **MFCC-GNB XtractNet** automatically if `external/DeepFake-Voice-Detection` exists (clone once):

```powershell
git clone https://github.com/SarthakAgase/DeepFake-Voice-Detection.git external/DeepFake-Voice-Detection
```

Weights are saved to `backend/models/voice_xtractnet.joblib` (~30KB). Retrain manually:

```powershell
cd backend
.\.venv\Scripts\python scripts\train_xtractnet_from_repo.py --data ..\external\DeepFake-Voice-Detection
```

## Face models

Place MediaPipe `face_landmarker.task` in `backend/models/` (gitignored). MiniFASNet `.pth` weights are included.

## Browser extension

See [`extension/README.md`](extension/README.md). Stack:

| Feature | Approach |
|---------|----------|
| **CallGuard** (Meet/Zoom) | Samples remote `video` frames → backend **MiniFASNet V1/V2 ensemble** (live PAD) + **ONNX deepfake** scorer (same stack as `/verify`) |
| **Transaction Shield** | Page DOM (card/IBAN/crypto fields, beneficiary language) + **TF‑IDF + RandomForest** (`transaction_shield_rf.joblib`) |
| **ScamSense** | Regex pattern features (urgency, coercion, authority, manipulation) fused with **RandomForest** on TF‑IDF (`scamsense_rf.joblib`) |

Retrain classifiers: `python backend/scripts/train_shield_models.py`

## Threat Lens (multi-source)

URL scans combine:

| Layer | What it does |
|-------|----------------|
| **UrlHaus** (abuse.ch) | Known malware download URLs |
| **Google Safe Browsing** | Industry phishing + malware blocklist (recommended) |
| **PhishTank** | Community verified phishing URLs |
| **Live page probe** | Redirect chain, password forms, title/brand mismatch |

```powershell
# backend/.env
ABUSE_CH_AUTH_KEY=your_abuse_ch_key
GOOGLE_SAFE_BROWSING_API_KEY=your_google_api_key   # Cloud Console → Safe Browsing API
PHISHTANK_APP_KEY=your_phishtank_key                 # optional, https://phishtank.org/
```

Restart uvicorn after changing `.env`.

## API (dev proxy)

- `GET /health`
- `POST /voice/analyze` (multipart audio)
- `POST /threat/url` | `/threat/qr` | `/threat/file`
- WebSocket ` /ws/stream` for liveness

## Repo

https://github.com/shubh000015/hemoshield