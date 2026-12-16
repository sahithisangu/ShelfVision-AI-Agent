from copy import deepcopy

INITIAL_INVENTORY = [
    {"product": "Atta", "stock_units": 18, "daily_demand_units": 3.0, "unit": "packs", "confidence": "medium"},
    {"product": "Rice", "stock_units": 25, "daily_demand_units": 5.0, "unit": "packs", "confidence": "medium"},
    {"product": "Oil", "stock_units": 12, "daily_demand_units": 3.0, "unit": "bottles", "confidence": "medium"},
    {"product": "Sugar", "stock_units": 6, "daily_demand_units": 3.0, "unit": "packs", "confidence": "low"},
]
DISTRIBUTORS = [
    {"name": "Metro Wholesale (simulated)", "price_factor": 1.00, "delivery_days": 1, "scheme": "No scheme"},
    {"name": "City Distributors (simulated)", "price_factor": 0.97, "delivery_days": 2, "scheme": "3% sample discount"},
    {"name": "Local Supply Hub (simulated)", "price_factor": 1.03, "delivery_days": 1, "scheme": "Fast delivery"},
]
_inventory = deepcopy(INITIAL_INVENTORY)
_orders = {}

def get_inventory():
    return deepcopy(_inventory)

def update_stock(product: str, stock_units: int):
    for item in _inventory:
        if item["product"].lower() == product.lower():
            item["stock_units"] = max(0, int(stock_units))
            return deepcopy(item)
    return None

def save_order(order):
    _orders[order["order_id"]] = deepcopy(order)
    return deepcopy(order)

def get_order(order_id):
    order = _orders.get(order_id)
    return deepcopy(order) if order else None

def approve_order(order_id):
    if order_id not in _orders:
        return None
    _orders[order_id]["status"] = "approved_in_demo"
    return deepcopy(_orders[order_id])
