from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from backend.data import (
    add_product,
    approve_order,
    delete_product,
    get_inventory,
    get_order,
    initialize_database,
    list_orders,
    save_order,
    update_product,
    update_stock,
)
from backend.services.estimator import apply_owner_confirmation, estimate_stock
from backend.services.restock import build_order

app = FastAPI(
    title="ShelfVision API",
    description="Backend API for the ShelfVision kirana-store restocking assistant MVP.",
    version="0.2.0",
)


@app.on_event("startup")
def startup() -> None:
    initialize_database()


class ProductCreate(BaseModel):
    product: str = Field(min_length=1, max_length=80)
    stock_units: int = Field(ge=0)
    daily_demand_units: float = Field(ge=0)
    unit: str = Field(min_length=1, max_length=30)


class ProductUpdate(BaseModel):
    stock_units: int | None = Field(default=None, ge=0)
    daily_demand_units: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=30)


class EstimateRequest(BaseModel):
    product: str | None = None
    stock_override: int | None = Field(default=None, ge=0)


class VoiceConfirmation(BaseModel):
    product: str = Field(min_length=1, max_length=80)
    answer: str = Field(min_length=1, max_length=20)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "project": "ShelfVision", "mode": "hackathon_mvp"}


@app.get("/inventory")
def inventory() -> dict[str, list[dict[str, Any]]]:
    return {"items": get_inventory()}


@app.post("/inventory", status_code=201)
def create_inventory_item(request: ProductCreate) -> dict[str, Any]:
    product = request.product.strip()
    unit = request.unit.strip()
    if not product or not unit:
        raise HTTPException(status_code=422, detail="Product name and unit cannot be blank.")
    item = add_product(product, request.stock_units, request.daily_demand_units, unit)
    if item is None:
        raise HTTPException(status_code=409, detail="A product with this name already exists.")
    return {"item": item}


@app.put("/inventory/{product}")
def edit_inventory_item(product: str, request: ProductUpdate) -> dict[str, Any]:
    changes = request.model_dump(exclude_unset=True, exclude_none=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Provide at least one field to update.")
    if "unit" in changes and changes["unit"] is not None:
        changes["unit"] = changes["unit"].strip()
        if not changes["unit"]:
            raise HTTPException(status_code=422, detail="Unit cannot be blank.")
    item = update_product(product, changes)
    if item is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    return {"item": item}


@app.delete("/inventory/{product}")
def remove_inventory_item(product: str) -> dict[str, str]:
    if not delete_product(product):
        raise HTTPException(status_code=404, detail="Product not found.")
    return {"message": f"{product} removed from inventory."}


@app.post("/shelf/analyze")
async def analyze_shelf(image: UploadFile = File(...)) -> dict[str, Any]:
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload an image file.")
    content = await image.read(8 * 1024 * 1024 + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image must be 8 MB or smaller.")

    # This is intentionally sample output until a real vision model is integrated.
    return {
        "filename": image.filename,
        "bytes_received": len(content),
        "analysis_mode": "simulated_demo_result",
        "message": "Image received. No production computer-vision model is connected yet.",
        "detected_products": [
            {"product": "Atta", "visible_stock": "medium", "confidence": "simulated"},
            {"product": "Rice", "visible_stock": "medium", "confidence": "simulated"},
            {"product": "Oil", "visible_stock": "low", "confidence": "simulated"},
            {"product": "Sugar", "visible_stock": "low", "confidence": "simulated"},
        ],
    }


@app.post("/stock/estimate")
def stock_estimate(request: EstimateRequest | None = None) -> dict[str, Any]:
    if request and request.stock_override is not None:
        if not request.product:
            raise HTTPException(status_code=400, detail="Product is required with stock_override.")
        if update_stock(request.product, request.stock_override) is None:
            raise HTTPException(status_code=404, detail="Product not found.")
    return {
        "estimates": estimate_stock(get_inventory()),
        "data_note": "Demand values are demo assumptions. Payment patterns are indirect signals, not product-level sales records.",
    }


@app.post("/voice/confirm")
def voice_confirm(request: VoiceConfirmation) -> dict[str, Any]:
    answer = request.answer.strip().lower()
    yes_values = {"yes", "y", "haan"}
    no_values = {"no", "n", "nahi"}
    if answer not in yes_values | no_values:
        raise HTTPException(status_code=400, detail="For this text-based demo, answer yes or no.")

    item = apply_owner_confirmation(get_inventory(), request.product, answer in yes_values)
    if item is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    update_product(
        item["product"],
        {"stock_units": item["stock_units"], "confidence": "owner-confirmed"},
    )
    return {
        "message": f"Owner confirmation recorded for {item['product']}.",
        "updated_item": item,
        "voice_mode": "text_simulation",
        "note": "Speech recognition and audio playback are not connected in this MVP.",
    }


@app.post("/restock/draft", status_code=201)
def restock_draft() -> dict[str, Any]:
    # Return the order object at the top level to preserve the existing Streamlit UI contract.
    return save_order(build_order(estimate_stock(get_inventory())))


@app.get("/orders")
def orders() -> dict[str, list[dict[str, Any]]]:
    return {"orders": list_orders()}


@app.get("/orders/{order_id}")
def order_detail(order_id: str) -> dict[str, Any]:
    order = get_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return {"order": order}


@app.post("/orders/{order_id}/approve")
def approve(order_id: str) -> dict[str, Any]:
    order = approve_order(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found.")
    return {
        "order": order,
        "message": "Order approved in this demo only. No purchase order or WhatsApp message was sent.",
    }
