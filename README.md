# ShelfVision — Hackathon MVP

**Spot the gap. Restock before zero.**

ShelfVision is a prototype of the kirana-store restocking assistant described in the Paytm Build for India AI Hackathon pitch. It demonstrates this workflow:

1. Upload a shelf photo.
2. Review clearly labelled sample product-recognition output.
3. Estimate stock depletion using starting stock and synthetic payment-pattern demand signals.
4. Record an owner confirmation when the estimate is uncertain.
5. Compare simulated distributors and prepare an order draft for owner approval.

> **Honest prototype scope:** This MVP uses deterministic sample inventory and synthetic demand patterns. Shelf-photo recognition and distributor catalogues are simulated. It does not connect to Paytm, banks, live distributors, or WhatsApp. QR payment timing/amounts are only indirect demand signals and do not identify purchased products.

## Architecture

```text
Streamlit owner interface
        |
        v
FastAPI application
        |
        +--> Shelf / invoice vision responsibility (image upload + labelled demo output)
        +--> Stock estimator (sample starting stock + synthetic demand prior)
        +--> Voice loop (text-based yes/no confirmation simulation)
        +--> Restock agent (simulated distributor comparison + order draft)
        |
        v
In-memory demo data (replaceable with PostgreSQL)
```

The pitch proposes a central AI Agent Orchestrator coordinating four agents: Shelf & Invoice Vision, Stock Estimator, Voice Loop, and Restock Agent. The MVP exposes these responsibilities as separate API routes/modules.

## Technology

The proposed production stack includes Flutter, Python/FastAPI, PostgreSQL, Gemini Vision, Document AI OCR, STT/TTS, WhatsApp, and Google Cloud. This small local MVP currently uses **Streamlit + FastAPI + Python** and sample data. Other integrations are future milestones, not completed features.

## Run locally (Python 3.10+)

Create and activate a virtual environment:

**Windows PowerShell**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install packages:
```bash
pip install -r requirements.txt
```

Start the API in terminal 1:
```bash
uvicorn backend.main:app --reload --port 8000
```

Start the interface in terminal 2:
```bash
streamlit run frontend/app.py
```

Open the Streamlit URL displayed in the terminal. API documentation: http://127.0.0.1:8000/docs.

## Demo flow

1. Upload a shelf photo. The endpoint accepts it and returns explicitly labelled simulated recognition output.
2. Review estimated stock and days-to-zero.
3. Submit a yes/no owner confirmation using the text-based voice-loop simulation.
4. Generate a simulated distributor comparison and restocking draft.
5. Approve the draft in the demo. No real purchase order or WhatsApp message is sent.

## API endpoints

- `GET /health` — health check
- `GET /inventory` — sample inventory
- `POST /shelf/analyze` — accepts an image and returns labelled sample recognition output
- `POST /stock/estimate` — calculates days-to-zero
- `POST /voice/confirm` — records a yes/no owner correction
- `POST /restock/draft` — generates a simulated order draft
- `POST /orders/{order_id}/approve` — marks the draft approved in the demo only

## Privacy and safety

- Use only synthetic demo data.
- Do not upload payer identities, bank statements, payment screenshots, or personal customer information.
- Never store UPI PINs, OTPs, passwords, or API secrets in this repository.
- No real Paytm or bank connection is present.

## Next milestones

- Integrate a real vision model and confidence scoring for shelf images.
- Add invoice OCR and owner validation of extracted quantities.
- Add PostgreSQL persistence.
- Add Hindi/English speech-to-text and text-to-speech.
- Use permitted transaction data only where access, consent, and permissions allow.
- Integrate real distributor catalogues and WhatsApp after obtaining required access.
- Add authentication, audit logs, encryption, retention controls, and privacy review before any pilot.
