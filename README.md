# ShelfVision — AI Restocking Assistant

**Spot the gap. Restock before zero.**

ShelfVision is a hackathon MVP for a kirana-store restocking assistant. The backend provides persistent inventory management, stock estimates, owner confirmation, and draft restocking orders.

## Current implementation

- **FastAPI backend:** REST endpoints with request validation and Swagger documentation.
- **SQLite persistence:** inventory and demo order drafts remain available after restarting the API.
- **Inventory management:** create, view, update, and delete products.
- **Stock estimation:** days-to-zero and reorder quantity from configured sample demand assumptions.
- **Shelf upload:** validates and receives an image; the returned recognition examples are explicitly simulated.
- **Owner confirmation:** text-based yes/no flow; this is not speech recognition.
- **Restocking:** simulated distributor comparison and owner-approved demo order drafts.

> **Important scope boundary:** This repository does not currently connect to Paytm, bank accounts, real distributor catalogues, WhatsApp, or a production shelf-recognition model. Demand numbers and distributor offers are sample values. Payment patterns are indirect signals and must not be treated as product-level sales records.

## Architecture

```text
Streamlit frontend
       |
       | HTTP requests
       v
FastAPI application
       |
       +--> Inventory API
       +--> Shelf upload endpoint (validation + clearly labelled demo output)
       +--> Stock estimator
       +--> Owner confirmation endpoint (text simulation)
       +--> Restock/order endpoints
       |
       v
SQLite database (data/shelfvision.db)
```

The SQLite file is generated locally and excluded from Git. The initial sample inventory is inserted only when the database is first created.

## Run locally

Use Python 3.10 or newer.

### 1. Create and activate a virtual environment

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

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Start the backend

From the repository root:

```bash
uvicorn backend.main:app --reload --port 8000
```

Open the interactive API docs at http://127.0.0.1:8000/docs.

### 4. Start the Streamlit frontend

Open a second terminal, activate the same virtual environment, and run:

```bash
streamlit run frontend/app.py
```

By default, the frontend connects to http://127.0.0.1:8000. To use another API URL, set `SHELFVISION_API_URL`.

### 5. Run tests

```bash
python -m pytest -v
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/inventory` | List inventory |
| POST | `/inventory` | Add a product |
| PUT | `/inventory/{product}` | Update product fields |
| DELETE | `/inventory/{product}` | Remove a product |
| POST | `/shelf/analyze` | Validate and receive a shelf image |
| POST | `/stock/estimate` | Calculate days-to-zero and reorder quantities |
| POST | `/voice/confirm` | Record a text-based owner confirmation |
| POST | `/restock/draft` | Generate and save a simulated order draft |
| GET | `/orders` | List saved demo orders |
| GET | `/orders/{order_id}` | Retrieve one order |
| POST | `/orders/{order_id}/approve` | Approve an order in the demo only |

## Example API requests

Add an inventory item:

```bash
curl -X POST http://127.0.0.1:8000/inventory \
  -H "Content-Type: application/json" \
  -d '{"product":"Tea","stock_units":10,"daily_demand_units":2,"unit":"packs"}'
```

Update its stock:

```bash
curl -X PUT http://127.0.0.1:8000/inventory/Tea \
  -H "Content-Type: application/json" \
  -d '{"stock_units":7}'
```

## Next development milestones

1. Integrate and evaluate a real shelf/product recognition model.
2. Add invoice OCR with owner verification of extracted quantities.
3. Add a real voice interface with speech-to-text and text-to-speech.
4. Replace sample demand assumptions with consented, appropriately aggregated data sources.
5. Integrate real distributor catalogues and order channels only after obtaining authorized access.
6. Add authentication, authorization, audit logs, backups, and privacy controls before any real-store pilot.

## Privacy and security

- Keep credentials and API keys in environment variables; never commit secrets.
- Do not upload customer personal information, payer identities, bank statements, UPI PINs, or OTPs.
- The local SQLite database contains only prototype inventory and order data.
- Demo approval does not send any real purchase order.
