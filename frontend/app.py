import os
import requests
import streamlit as st

API = os.getenv("SHELFVISION_API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="ShelfVision", page_icon="🛒", layout="wide")
st.markdown("""<style>
.stApp {background: #f5f8ff;}
h1 {color: #10244d;}
[data-testid="stMetric"] {background: white; padding: 14px; border-radius: 12px;}
</style>""", unsafe_allow_html=True)

st.title("🛒 ShelfVision")
st.markdown("### Spot the gap. Restock before zero.")
st.caption("AI restocking assistant for kirana stores · Hackathon MVP")
st.info("DEMO MODE: shelf recognition, inventory, demand signals, and distributor options are simulated. No live Paytm, bank, distributor, or WhatsApp integration is active.")

try:
    requests.get(f"{API}/health", timeout=3).raise_for_status()
except requests.RequestException:
    st.error(f"Cannot reach API at {API}. Start it with: uvicorn backend.main:app --reload --port 8000")
    st.stop()

scan_tab, stock_tab, order_tab = st.tabs(["1 · Scan shelf", "2 · Estimate & confirm", "3 · Restock order"])
with scan_tab:
    photo = st.file_uploader("Upload a shelf photo", type=["png", "jpg", "jpeg"])
    if photo and st.button("Analyze shelf photo", type="primary"):
        response = requests.post(f"{API}/shelf/analyze",
            files={"image": (photo.name, photo.getvalue(), photo.type)}, timeout=20)
        if response.ok:
            result = response.json()
            st.success("Image received.")
            st.write(result["message"])
            st.dataframe(result["detected_products"], use_container_width=True)
        else:
            st.error(response.text)

with stock_tab:
    response = requests.post(f"{API}/stock/estimate", json={}, timeout=10)
    if response.ok:
        estimates = response.json()["estimates"]
        st.dataframe([{"Product": x["product"], "Stock": f'{x["stock_units"]} {x["unit"]}',
            "Days to zero": x["days_to_zero"], "Risk": x["risk"].upper(),
            "Suggested reorder": x["estimated_reorder_units"]} for x in estimates],
            use_container_width=True, hide_index=True)
        st.caption(response.json()["data_note"])
        st.markdown("**Owner confirmation (text simulation)**")
        product = st.selectbox("Product", ["Atta", "Rice", "Oil", "Sugar"])
        answer = st.radio("Is stock still available?", ["yes", "no"], horizontal=True)
        if st.button("Submit confirmation"):
            r = requests.post(f"{API}/voice/confirm", json={"product": product, "answer": answer})
            if r.ok:
                st.success(r.json()["message"])
                st.caption(r.json()["note"])
            else:
                st.error(r.text)
    else:
        st.error(response.text)

with order_tab:
    st.write("Compare simulated distributors and prepare a draft. Nothing is sent automatically.")
    if st.button("Generate draft order", type="primary"):
        r = requests.post(f"{API}/restock/draft")
        if r.ok:
            st.session_state["order"] = r.json()
        else:
            st.error(r.text)
    order = st.session_state.get("order")
    if order:
        st.write("Draft ID:", order["order_id"])
        st.write("Recommended simulated distributor:", order["recommended_distributor"])
        st.dataframe(order["lines"], use_container_width=True, hide_index=True)
        st.dataframe(order["distributor_options"], use_container_width=True, hide_index=True)
        st.warning(order["note"])
        if st.button("Approve order (demo only)"):
            r = requests.post(f'{API}/orders/{order["order_id"]}/approve')
            if r.ok:
                st.success(r.json()["message"])
            else:
                st.error(r.text)

st.divider()
st.caption("Owner approval is required. Demo approval does not place a real order.")
