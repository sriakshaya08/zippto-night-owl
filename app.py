import streamlit as st
import pandas as pd
import glob

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl")
st.subheader("Are late-night orders making or losing money?")

@st.cache_data
def load_data():
    files = sorted(glob.glob("orders_part_*.csv"))

    if not files:
        st.error("Order CSV files not found in the repository.")
        st.stop()

    orders = pd.concat(
        [pd.read_csv(file) for file in files],
        ignore_index=True
    )

    orders["created_at_ist"] = pd.to_datetime(orders["created_at_ist"])

    return orders

orders = load_data()

st.success(f"Successfully loaded {len(orders):,} order records!")

st.write("### Dataset Preview")
st.dataframe(orders.head(10), use_container_width=True)
