from math import ceil

def estimate_stock(inventory):
    results = []
    for item in inventory:
        demand = max(float(item["daily_demand_units"]), 0.1)
        days = round(float(item["stock_units"]) / demand, 1)
        results.append({
            **item,
            "days_to_zero": days,
            "risk": "high" if days <= 2 else "medium" if days <= 5 else "low",
            "estimated_reorder_units": max(0, ceil(demand * 5 - float(item["stock_units"]))),
            "signal_note": "Synthetic payment-pattern demand prior; not item-level sales data."
        })
    return results

def apply_owner_confirmation(inventory, product, has_stock):
    for item in inventory:
        if item["product"].lower() == product.lower():
            item["stock_units"] = max(item["stock_units"], 3) if has_stock else 0
            item["confidence"] = "owner-confirmed"
            return item
    return None
