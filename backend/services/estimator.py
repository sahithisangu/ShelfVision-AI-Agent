from math import ceil


def estimate_stock(inventory):
    """Estimate days until stock-out from the configured demo demand prior."""
    results = []
    for item in inventory:
        demand = max(float(item["daily_demand_units"]), 0.1)
        days = round(float(item["stock_units"]) / demand, 1)
        results.append({
            **item,
            "days_to_zero": days,
            "risk": "high" if days <= 2 else "medium" if days <= 5 else "low",
            "estimated_reorder_units": max(0, ceil(demand * 5 - float(item["stock_units"]))),
            "signal_note": "Synthetic demand prior for this demo; not verified item-level sales data.",
        })
    return results


def apply_owner_confirmation(inventory, product, has_stock):
    """Apply an owner's yes/no confirmation without inventing a stock quantity."""
    for item in inventory:
        if item["product"].lower() == product.lower():
            if not has_stock:
                item["stock_units"] = 0
            item["confidence"] = "owner-confirmed"
            return item
    return None
