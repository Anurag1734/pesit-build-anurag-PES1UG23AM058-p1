import streamlit as st

from triage import ESCALATE, RETRY, RETURN, build_triage_table, load_attempts

st.title("Failed delivery triage")

attempts = load_attempts()
table = build_triage_table(attempts)

st.caption(f"{len(attempts)} attempts, as of {attempts['attempted_at'].max():%Y-%m-%d %H:%M}")

hub = st.selectbox("Hub", ["All hubs"] + sorted(table["hub"].unique()))
view = table if hub == "All hubs" else table[table["hub"] == hub]

col1, col2, col3 = st.columns(3)
col1.metric(RETRY, (view["decision"] == RETRY).sum())
col2.metric(RETURN, (view["decision"] == RETURN).sum())
col3.metric(ESCALATE, (view["decision"] == ESCALATE).sum())

st.dataframe(view, hide_index=True)

st.subheader("Attempt history")
shipment = st.selectbox("Shipment", view["shipment_id"])
history = attempts[attempts["shipment_id"] == shipment]
st.dataframe(history[["attempted_at", "hub", "outcome"]], hide_index=True)
