from uuid import uuid4
from backend.data import DISTRIBUTORS

def build_order(estimates):
    at_risk = [x for x in estimates if x["days_to_zero"] <= 5 and x["estimated_reorder_units"] > 0]
    lines = [
        {"product": x["product"], "quantity": x["estimated_reorder_units"],
         "unit": x["unit"], "reason": f"Estimated {x['days_to_zero']} days until stock-out"}
        for x in at_risk
    ]
    comparison = [
        {"distributor": d["name"], "delivery_days": d["delivery_days"],
         "scheme": d["scheme"], "price_factor": d["price_factor"]}
        for d in DISTRIBUTORS
    ]
    return {
        "order_id": str(uuid4())[:8],
        "status": "draft_pending_owner_approval",
        "lines": lines,
        "distributor_options": comparison,
        "recommended_distributor": min(comparison, key=lambda x: (x["price_factor"], x["delivery_days"]))["distributor"],
        "approval_required": True,
        "note": "Simulated distributor options. No order has been sent."
    }
