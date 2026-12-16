import os
from typing import Any

import requests
import streamlit as st

API_BASE_URL = os.getenv("SHELFVISION_API_URL", "http://127.0.0.1:8000")
TIMEOUT = 15

st.set_page_config(
    page_title="ShelfVision | Merchant Assistant",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stApp { background: #f6f7fb; }
      .block-container { padding-top: 1.8rem; padding-bottom: 2.5rem; }
      h1, h2, h3 { color: #172554; }
      [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e7eaf2;
        padding: 16px 18px; border-radius: 12px;
      }
      .hero {
        background: linear-gradient(110deg, #172554, #3155a4);
        color: white; padding: 24px 28px; border-radius: 16px;
        margin-bottom: 18px;
      }
      .hero h1 { color: white; margin: 0; }
      .hero p { color: #e5eaff; margin: 5px 0 0 0; }
      .muted { color: #64748b; font-size: 0.9rem; }
      .risk-high { color: #b91c1c; font-weight: 700; }
      .risk-medium { color: #c2410c; font-weight: 700; }
      .risk-low { color: #15803d; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "order" not in st.session_state:
    st.session_state.order = None
if "last_scan" not in st.session_state:
    st.session_state.last_scan = None


def api_request(method: str, path: str, **kwargs: Any):
    """Call the backend and return (JSON, error). Never let a request crash the UI."""
    try:
        response = requests.request(
            method,
            f"{API_BASE_URL}{path}",
            timeout=kwargs.pop("timeout", TIMEOUT),
            **kwargs,
        )
        response.raise_for_status()
        if not response.content:
            return {}, None
        return response.json(), None
    except requests.RequestException as exc:
        detail = ""
        if getattr(exc, "response", None) is not None:
            detail = f" — {exc.response.text[:400]}"
        return None, f"{exc}{detail}"
    except ValueError:
        return None, "The backend returned a response that was not valid JSON."


def load_inventory():
    inventory_data, inventory_error = api_request("GET", "/inventory")
    estimate_data, estimate_error = api_request("POST", "/stock/estimate", json={})
    if inventory_error:
        return None, None, inventory_error
    if estimate_error:
        return inventory_data.get("items", []), None, estimate_error
    return (
        inventory_data.get("items", []),
        estimate_data.get("estimates", []),
        None,
    )


def risk_label(value):
    level = str(value or "unknown").lower()
    if level == "high":
        return "🔴 High"
    if level == "medium":
        return "🟠 Medium"
    if level == "low":
        return "🟢 Low"
    return level.title()


def show_estimates(estimates):
    if not estimates:
        st.info("No stock estimates are available yet.")
        return
    rows = []
    for item in estimates:
        rows.append(
            {
                "Product": item.get("product", "—"),
                "Stock": f'{item.get("stock_units", "—")} {item.get("unit", "")}'.strip(),
                "Daily demand": item.get("daily_demand_units", "—"),
                "Days to zero": item.get("days_to_zero", "—"),
                "Risk": risk_label(item.get("risk")),
                "Suggested reorder": item.get("estimated_reorder_units", "—"),
                "Confidence": item.get("confidence", "—"),
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def show_error(message):
    st.error(f"Backend request failed: {message}")


st.markdown(
    """
    <div class="hero">
      <h1>🛒 ShelfVision</h1>
      <p><strong>Spot the gap. Restock before zero.</strong></p>
      <p>AI-powered inventory and restocking assistant for kirana stores.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("ShelfVision")
    st.caption("Merchant workspace")
    page = st.radio(
        "Navigate",
        ["Dashboard", "Shelf Scanning", "Inventory", "Owner Confirmation", "Restock Orders"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption(f"API: {API_BASE_URL}")
    health, health_error = api_request("GET", "/health", timeout=4)
    if health_error:
        st.error("Backend offline")
        st.caption("Start FastAPI in another terminal.")
    else:
        st.success("Backend connected")
    st.caption("Hackathon MVP · Demo environment")

inventory, estimates, load_error = load_inventory()
if load_error:
    show_error(load_error)
    inventory = inventory or []
    estimates = estimates or []

high_count = sum(1 for x in estimates if str(x.get("risk", "")).lower() == "high")
attention_count = sum(
    1 for x in estimates if str(x.get("risk", "")).lower() in {"high", "medium"}
)
low_stock_count = sum(
    1 for x in estimates
    if str(x.get("risk", "")).lower() in {"high", "medium"}
)
product_count = len(inventory)

if page == "Dashboard":
    st.subheader("Store overview")
    st.caption("A live view of inventory and stock-out risk from the ShelfVision backend.")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Products tracked", product_count)
    m2.metric("Need attention", attention_count)
    m3.metric("High risk", high_count)
    m4.metric("Running low", low_stock_count)
    left, right = st.columns([1.5, 1])
    with left:
        st.markdown("### Inventory at a glance")
        show_estimates(estimates)
    with right:
        st.markdown("### Next actions")
        st.write("1. Scan a shelf photo to review visible products.")
        st.write("2. Confirm uncertain stock with a quick yes/no response.")
        st.write("3. Prepare and approve a replenishment draft.")
        if st.button("Refresh dashboard", use_container_width=True):
            st.rerun()
    st.info(
        "Demo scope: stock demand inputs and distributor options are synthetic. "
        "Shelf recognition is simulated by the backend; no live Paytm or WhatsApp integration is active."
    )

elif page == "Shelf Scanning":
    st.subheader("Shelf scanning")
    st.write("Upload a clear shelf photo. The image is sent to the backend for analysis.")
    photo = st.file_uploader(
        "Choose a shelf image",
        type=["png", "jpg", "jpeg"],
        help="PNG or JPG, maximum 8 MB.",
    )
    if photo:
        st.image(photo, caption=photo.name, use_container_width=True)
        if st.button("Analyze shelf", type="primary", use_container_width=True):
            if photo.size > 8 * 1024 * 1024:
                st.error("Image must be 8 MB or smaller.")
            else:
                with st.spinner("Sending image to ShelfVision..."):
                    result, error = api_request(
                        "POST",
                        "/shelf/analyze",
                        files={"image": (photo.name, photo.getvalue(), photo.type)},
                        timeout=30,
                    )
                if error:
                    show_error(error)
                else:
                    st.session_state.last_scan = result
                    st.success("Shelf image received and analyzed by the demo endpoint.")
    scan = st.session_state.last_scan
    if scan:
        st.markdown("### Recognition results")
        if scan.get("analysis_mode") == "simulated_demo_result":
            st.warning("Simulated recognition output — no live computer-vision model is running.")
        if scan.get("message"):
            st.caption(scan["message"])
        products = scan.get("detected_products", [])
        if products:
            st.dataframe(
                [
                    {
                        "Product": x.get("product", "—"),
                        "Visible stock": x.get("visible_stock", "—"),
                        "Confidence": x.get("confidence", "—"),
                    }
                    for x in products
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("The backend did not return detected products.")

elif page == "Inventory":
    st.subheader("Inventory and stock-out estimates")
    if st.button("Refresh inventory", type="primary"):
        st.rerun()
    if estimates:
        show_estimates(estimates)
        note = None
        _, estimate_error = api_request("POST", "/stock/estimate", json={})
        if not estimate_error:
            fresh, _ = api_request("POST", "/stock/estimate", json={})
            if fresh:
                note = fresh.get("data_note")
        if note:
            st.caption(note)
    elif not load_error:
        st.info("No inventory items returned by the backend.")


elif page == "Owner Confirmation":
    st.subheader("Quick owner confirmation")
    st.write("ShelfVision can ask a short question when an inventory estimate is uncertain.")

    if "confirmation_result" in st.session_state:
        confirmation = st.session_state.confirmation_result
        st.success(confirmation.get("message", "Owner confirmation recorded."))
        if confirmation.get("note"):
            st.caption(confirmation["note"])

    if inventory:
        product_names = [x.get("product") for x in inventory if x.get("product")]
        selected_product = st.selectbox("Product to confirm", product_names)
        st.info(f"**Is {selected_product} still available in the store?**")

        answer = st.radio(
            "Your answer",
            ["yes", "no"],
            format_func=lambda x: "Yes, available" if x == "yes" else "No, out of stock",
            horizontal=True,
        )

        if st.button("Submit confirmation", type="primary"):
            result, error = api_request(
                "POST",
                "/voice/confirm",
                json={"product": selected_product, "answer": answer},
            )
            if error:
                show_error(error)
            else:
                st.session_state.confirmation_result = result
                st.rerun()

        st.caption("Text-based interaction only. Microphone and speech recognition are not implemented.")
    else:
        st.info("Inventory is unavailable. Connect the backend to confirm stock.")

elif page == "Restock Orders":
    st.subheader("Restocking recommendations")
    st.write("Compare simulated suppliers, create a draft, and approve it as the store owner.")
    at_risk = [
        x for x in estimates
        if float(x.get("days_to_zero", 9999)) <= 5
        and int(x.get("estimated_reorder_units", 0)) > 0
    ]
    if at_risk:
        st.markdown("### Products to consider restocking")
        st.dataframe(
            [
                {
                    "Product": x.get("product"),
                    "Suggested quantity": f'{x.get("estimated_reorder_units")} {x.get("unit", "")}'.strip(),
                    "Days to zero": x.get("days_to_zero"),
                    "Risk": risk_label(x.get("risk")),
                }
                for x in at_risk
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No products currently meet the backend's restocking criteria.")

    if st.button("Generate order draft", type="primary", use_container_width=True):
        order, error = api_request("POST", "/restock/draft")
        if error:
            show_error(error)
        else:
            st.session_state.order = order
            st.success("Restocking draft generated.")

    order = st.session_state.order
    if order:
        st.divider()
        st.markdown("### Review order")
        st.write(f"**Order ID:** {order.get('order_id', '—')}")
        st.write(f"**Status:** {order.get('status', '—')}")
        st.write(f"**Recommended distributor:** {order.get('recommended_distributor', '—')}")
        lines = order.get("lines", [])
        if lines:
            st.markdown("**Order items**")
            st.dataframe(lines, use_container_width=True, hide_index=True)
        else:
            st.info("The backend returned an order draft with no line items.")
        options = order.get("distributor_options", [])
        if options:
            st.markdown("**Distributor comparison (simulated)**")
            st.dataframe(options, use_container_width=True, hide_index=True)
        if order.get("note"):
            st.caption(order["note"])
        status = str(order.get("status", "")).lower()
        if status in {"approved_in_demo", "approved"}:
            st.success("This demo order has already been approved.")
        elif order.get("order_id"):
            if st.button("Approve restocking order", type="primary", use_container_width=True):
                approved, error = api_request(
                    "POST", f'/orders/{order["order_id"]}/approve'
                )
                if error:
                    show_error(error)
                else:
                    st.session_state.order = approved.get("order", order)
                    st.success(approved.get("message", "Order approved in demo."))
                    st.rerun()
        st.warning("Demo approval only. No WhatsApp message or real purchase order is sent.")

st.divider()
st.caption(
    "ShelfVision · Owner approval is required. Simulated recognition, demand signals, "
    "and distributor options are clearly labelled; no real order is transmitted."
)
