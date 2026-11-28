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

## API (dev proxy)

- `GET /health`
- `POST /voice/analyze` (multipart audio)
- `POST /threat/url` | `/threat/qr` | `/threat/file`
- WebSocket ` /ws/stream` for liveness

## Repo

https://github.com/shubh000015/hemoshield