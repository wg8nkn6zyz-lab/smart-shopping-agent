import pandas as pd
import streamlit as st

from agent import PRIORITY_POINTS, run_agent

st.set_page_config(page_title="Smart Shopping Agent", page_icon="🛒", layout="wide")
st.markdown("""<style>
.hero{background:linear-gradient(120deg,#0b3d91,#2f7df6);color:#fff;
      padding:28px 32px;border-radius:18px;margin-bottom:18px}
.hero h1{color:#fff;margin:0;padding:0}
[data-testid="stMetric"]{background:#fff;border:1px solid #d6e4ff;
      border-left:6px solid #1d5fd6;border-radius:12px;padding:14px}
</style>
<div class="hero"><h1>🛒 Smart Shopping Agent</h1>
Tell me your budget and list. I decide what is worth buying.</div>""",
            unsafe_allow_html=True)

SAMPLE = pd.DataFrame(
    [("Rice 5kg", "Al-Noor Market", 9000, 2, "Essential", 3),
     ("Rice 5kg", "City Mall", 12500, 2, "Essential", 5),
     ("Cooking oil", "Al-Noor Market", 3000, 3, "Essential", 3),
     ("Cooking oil", "City Mall", 4000, 3, "Essential", 4),
     ("Chicken", "Fresh Shop", 6000, 4, "High", 4),
     ("Chicken", "City Mall", 7500, 4, "High", 5),
     ("Detergent", "Al-Noor Market", 8000, 1, "Medium", 3),
     ("Coffee", "City Mall", 11000, 1, "Low", 4),
     ("Chocolate box", "Fresh Shop", 15000, 1, "Low", 4)],
    columns=["product", "store", "price", "qty", "priority", "quality"])

budget = st.number_input("Your budget (IQD)", min_value=0, value=60000, step=5000)

st.subheader("Shopping list")
st.caption("Add rows at the bottom. Repeat a product name with another store to compare prices.")
table = st.data_editor(
    SAMPLE, num_rows="dynamic", hide_index=True, width="stretch",
    column_config={
        "product": st.column_config.TextColumn("Product"),
        "store": st.column_config.TextColumn("Store", default="Any store"),
        "price": st.column_config.NumberColumn("Price (IQD)", min_value=1, step=250),
        "qty": st.column_config.NumberColumn("Quantity", min_value=1, step=1, default=1),
        "priority": st.column_config.SelectboxColumn(
            "Importance", options=list(PRIORITY_POINTS), default="Medium"),
        "quality": st.column_config.NumberColumn(
            "Quality (1-5)", min_value=1, max_value=5, step=1, default=3),
    })

clean = table.dropna(subset=["product", "price"]).fillna(
    {"store": "Any store", "qty": 1, "priority": "Medium", "quality": 3})
offers = clean[clean["product"].str.strip() != ""].to_dict("records")
for o in offers:
    for k in ("price", "qty", "quality"):
        o[k] = int(o[k])

if st.button("✨ Let AI Decide", type="primary"):
    st.session_state.active = True

if not st.session_state.get("active"):
    st.info("Press Let AI Decide to start the agent.")
    st.stop()
if not offers:
    st.warning("Add at least one product with a price.")
    st.stop()

# Streamlit reruns on every change, so the agent reconsiders automatically
result = run_agent(offers, int(budget))
now = {c["Product"]: c["Store"] for c in result["cart"]}
state = (int(budget), str(offers))
if st.session_state.get("state") != state:
    old = st.session_state.get("now")
    changes = []
    if old is not None:
        changes += [f"Added {p}" for p in now if p not in old]
        changes += [f"Removed {p}" for p in old if p not in now]
        changes += [f"{p}: switched from {old[p]} to {now[p]}"
                    for p in now if p in old and old[p] != now[p]]
    st.session_state.update(state=state, now=now, changes=changes)

if st.session_state.changes:
    st.info("**I reconsidered my decision:** " + " | ".join(st.session_state.changes))
if result["missing"]:
    st.error("Budget too low for these essentials: " + ", ".join(result["missing"]))

a, b, c = st.columns(3)
a.metric("Total cost", f"{result['total']:,} IQD")
b.metric("Remaining", f"{result['remaining']:,} IQD")
c.metric("Products bought", len(result["cart"]))
if budget:
    st.progress(result["total"] / budget)

st.subheader("Final cart")
st.dataframe(result["cart"], hide_index=True, width="stretch")
st.subheader("Rejected products")
if result["rejected"]:
    st.dataframe(result["rejected"], hide_index=True, width="stretch")
else:
    st.success("Everything fits in your budget.")

with st.expander("How the agent decided", expanded=True):
    for i, line in enumerate(result["log"], 1):
        st.write(f"{i}. {line}")
    st.write("Rule: essentials first, then importance points (High 7, Medium 3, Low 1), "
             "then quality, then the lowest cost.")
