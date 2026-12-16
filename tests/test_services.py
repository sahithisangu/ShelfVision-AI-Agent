from backend.services.estimator import estimate_stock
from backend.services.restock import build_order

def test_estimator_calculates_days_to_zero():
    items = [{"product":"Sugar","stock_units":6,"daily_demand_units":3,"unit":"packs","confidence":"low"}]
    result = estimate_stock(items)
    assert result[0]["days_to_zero"] == 2.0
    assert result[0]["risk"] == "high"

def test_restock_order_requires_owner_approval():
    items = [{"product":"Sugar","stock_units":6,"daily_demand_units":3,"unit":"packs","confidence":"low"}]
    order = build_order(estimate_stock(items))
    assert order["approval_required"] is True
    assert order["status"] == "draft_pending_owner_approval"
    assert order["lines"][0]["product"] == "Sugar"
