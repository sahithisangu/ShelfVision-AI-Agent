from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from backend.data import get_inventory, update_stock, save_order, approve_order
from backend.services.estimator import estimate_stock, apply_owner_confirmation
from backend.services.restock import build_order

app = FastAPI(title="ShelfVision API",
    description="Hackathon MVP API for a proposed kirana-store AI restocking assistant.",
    version="0.1.0")

class EstimateRequest(BaseModel):
    product: str | None = None
    stock_override: int | None = Field(default=None, ge=0)

class VoiceConfirmation(BaseModel):
    product: str
    answer: str

@app.get("/health")
def health():
    return {"status": "ok", "project": "ShelfVision", "mode": "demo"}

@app.get("/inventory")
def inventory():
    return {"items": get_inventory()}

@app.post("/shelf/analyze")
async def analyze_shelf(image: UploadFile = File(...)):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    content = await image.read()
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 8 MB or smaller.")
    return {
        "filename": image.filename, "bytes_received": len(content),
        "analysis_mode": "simulated_demo_result",
        "message": "Image received. This MVP does not run a production vision model; output below is sample recognition.",
        "detected_products": [
            {"product": "Atta", "visible_stock": "medium", "confidence": "simulated"},
            {"product": "Rice", "visible_stock": "medium", "confidence": "simulated"},
            {"product": "Oil", "visible_stock": "low", "confidence": "simulated"},
            {"product": "Sugar", "visible_stock": "low", "confidence": "simulated"}
        ]
    }

@app.post("/stock/estimate")
def stock_estimate(request: EstimateRequest | None = None):
    items = get_inventory()
    if request and request.product and request.stock_override is not None:
        if not update_stock(request.product, request.stock_override):
            raise HTTPException(status_code=404, detail="Product not found.")
        items = get_inventory()
    return {"estimates": estimate_stock(items),
        "data_note": "Demand values are synthetic demo inputs. Payment patterns are indirect signals, not product-level sales records."}

@app.post("/voice/confirm")
def voice_confirm(request: VoiceConfirmation):
    answer = request.answer.strip().lower()
    if answer not in {"yes", "y", "no", "n", "haan", "nahi"}:
        raise HTTPException(status_code=400, detail="For this text-based demo, answer yes or no.")
    item = apply_owner_confirmation(get_inventory(), request.product, answer in {"yes", "y", "haan"})
    if not item:
        raise HTTPException(status_code=404, detail="Product not found.")
    update_stock(item["product"], item["stock_units"])
    return {"message": f"Owner confirmation recorded for {item['product']}.",
        "updated_item": item, "voice_mode": "text_simulation",
        "note": "Hindi/English speech recognition and audio playback are planned, not implemented."}

@app.post("/restock/draft")
def restock_draft():
    return save_order(build_order(estimate_stock(get_inventory())))

@app.post("/orders/{order_id}/approve")
def approve(order_id: str):
    order = approve_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return {"order": order, "message": "Order approved in this demo only. No WhatsApp message or purchase order was sent."}
