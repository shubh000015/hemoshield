# HemoShield Browser Extension (MV3)

## Load in Chrome / Edge

1. Start the HemoShield backend (`uvicorn` on port 8000).
2. Open `chrome://extensions` → **Developer mode** → **Load unpacked**.
3. Select this `extension/` folder.
4. Open the extension popup → set backend URL → **Save & ping** (should show `Backend OK`).

## Features

| Module | Where it runs | Backend |
|--------|----------------|---------|
| **CallGuard** | Google Meet, Zoom (`video` sampling) | `POST /extension/call/frame` — MiniFASNet PAD + ONNX deepfake scorer |
| **Transaction Shield** | Payment / checkout pages | `POST /extension/shield/scan` — DOM + TF‑IDF RandomForest |
| **ScamSense** | Same page scan | urgency, coercion, authority, manipulation patterns + RandomForest |

## Privacy

Frames and page text are sent to **your local backend** only (default `127.0.0.1:8000`), not to third parties.