import streamlit as st
import pandas as pd
import json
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

    orders = pd.concat(
        [pd.read_csv(file) for file in files],
        ignore_index=True
    )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"]
    )

    stores = pd.read_csv("stores.csv")
    rider_cost = pd.read_csv("cost_rider_by_hour.csv")

    with open("cost_sheet.json") as f:
        costs = json.load(f)

    return orders, stores, rider_cost, costs


orders, stores, rider_cost, costs = load_data()
st.write("EXPERIMENT GROUP CHECK:")
st.write(orders["experiment_group"].value_counts(dropna=False))

launch_date = pd.Timestamp("2026-09-28")

orders["hour"] = orders["created_at_ist"].dt.hour
orders["date"] = orders["created_at_ist"].dt.date

orders["period"] = orders["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

orders["week"] = (
    (orders["created_at_ist"] - launch_date).dt.days // 7 + 1
)

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()

st.sidebar.header("Dashboard Filters")

cities = ["All"] + sorted(orders["city"].dropna().unique())
selected_city = st.sidebar.selectbox("City", cities)

periods = ["All", "Day", "Night"]
selected_period = st.sidebar.selectbox("Period", periods)

weeks = ["All"] + sorted(
    orders["week"].dropna().unique().astype(int).tolist()
)
selected_week = st.sidebar.selectbox("Week", weeks)

groups = ["All"] + sorted(
    orders["experiment_group"].dropna().unique()
)
selected_group = st.sidebar.selectbox("Experiment Group", groups)

filtered = orders.copy()

if selected_city != "All":
    filtered = filtered[filtered["city"] == selected_city]

if selected_period != "All":
    filtered = filtered[filtered["period"] == selected_period]

if selected_week != "All":
    filtered = filtered[filtered["week"] == selected_week]

if selected_group != "All":
    filtered = filtered[
        filtered["experiment_group"] == selected_group
    ]

delivered = filtered[
    filtered["status"] == "DELIVERED"
].copy()

refunds = filtered[
    filtered["status"] == "REFUNDED"
].copy()

delivered["rider_cost"] = delivered["hour"].map(
    rider_cost.set_index("hour")["rider_cost_per_order"]
)

delivered["net_revenue"] = (
    costs["gross_margin_on_goods"]
    * (delivered["gmv"] - delivered["discount"])
    + delivered["delivery_fee"]
)

delivered["variable_margin"] = (
    delivered["net_revenue"]
    - delivered["rider_cost"]
    - costs["packaging_cost_per_order"]
)

total_orders = len(delivered)

gross_gmv = delivered["gmv"].sum()

refunded_gmv = abs(refunds["gmv"].sum())

net_gmv = gross_gmv - refunded_gmv

aov = gross_gmv / total_orders if total_orders else 0

variable_margin = delivered["variable_margin"].sum()

night_orders = delivered[
    delivered["period"] == "Night"
]

day_orders = delivered[
    delivered["period"] == "Day"
]

# Allocate fixed night-store costs across the selected night orders.
# The full cost includes store-nights even when there were no orders.
# Calculate fixed night-store costs

night_store_cost = 0

if selected_period != "Day":

    night_stores = stores[
        stores["night_enabled"] == True
    ]

    if selected_city != "All":
        night_stores = night_stores[
            night_stores["city"] == selected_city
        ]

    if selected_week == "All":
        calendar_nights = 56
    else:
        calendar_nights = 7

    full_store_cost = (
        len(night_stores)
        * calendar_nights
        * costs["night_store_cost_per_store_per_night_inr"]
    )

    if selected_group == "All":
        night_store_cost = full_store_cost

    else:
        all_night = orders[
            (orders["period"] == "Night")
            & (orders["status"] == "DELIVERED")
        ]

        if selected_city != "All":
            all_night = all_night[
                all_night["city"] == selected_city
            ]

        if selected_week != "All":
            all_night = all_night[
                all_night["week"] == selected_week
            ]

        total_night_count = len(all_night)
        selected_night_count = len(night_orders)

        if total_night_count > 0:
            night_store_cost = (
                full_store_cost
                * selected_night_count
                / total_night_count
            )


contribution_margin = variable_margin - night_store_cost

margin_per_order = (
    contribution_margin / total_orders
    if total_orders else 0
)

on_time_orders = delivered[
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
]

on_time_rate = (
    len(on_time_orders) / total_orders * 100
    if total_orders else 0
)

refund_rate = (
    refunded_gmv / gross_gmv * 100
    if gross_gmv else 0
)

night_customers = night_orders.groupby("customer_id").size()

repeat_rate = (
    (night_customers >= 2).sum()
    / len(night_customers) * 100
    if len(night_customers) else 0
)

st.markdown("---")
st.header("Business Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Delivered Orders", f"{total_orders:,}")
c2.metric("Gross GMV", f"₹{gross_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")
c4.metric("Contribution / Order", f"₹{margin_per_order:,.2f}")

c5, c6, c7, c8 = st.columns(4)

c5.metric("Net GMV", f"₹{net_gmv:,.0f}")
c6.metric("On-Time Delivery", f"{on_time_rate:.2f}%")
c7.metric("Night Repeat Rate", f"{repeat_rate:.2f}%")
c8.metric("Refund Rate", f"{refund_rate:.2f}%")

st.header("💡 Key Business Insight")

if margin_per_order >= 0:
    st.success(
        f"Overall contribution is positive: ₹{margin_per_order:.2f} per order."
    )
else:
    st.error(
        f"Overall contribution is negative: ₹{margin_per_order:.2f} per order."
    )

if not night_orders.empty:
    st.info(
        f"Night orders: {len(night_orders):,} | "
        f"Night variable margin: ₹{night_orders['variable_margin'].sum():,.2f}"
    )
st.markdown("---")

st.header("🌞 Day vs 🌙 Night Performance")

comparison = delivered.groupby("period").agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum"),
    AOV=("gmv", "mean"),
    Variable_Margin=("variable_margin", "sum")
).reset_index()

comparison["Store_Cost"] = comparison["period"].apply(
    lambda x: night_store_cost if x == "Night" else 0
)

comparison["Contribution_Margin"] = (
    comparison["Variable_Margin"] - comparison["Store_Cost"]
)

comparison["Margin_Per_Order"] = (
    comparison["Contribution_Margin"] / comparison["Orders"]
)

st.dataframe(comparison, use_container_width=True)

col1, col2 = st.columns(2)

with col1:
    st.subheader("Orders by Period")
    st.bar_chart(
        delivered.groupby("period")["order_id"].count()
    )

with col2:
    st.subheader("Average Order Value")
    st.bar_chart(
        delivered.groupby("period")["gmv"].mean()
    )

st.markdown("---")

st.header("🏙️ City Performance")

city_data = delivered.groupby("city").agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum"),
    AOV=("gmv", "mean"),
    Variable_Margin=("variable_margin", "sum")
).reset_index()

st.dataframe(city_data, use_container_width=True)

st.bar_chart(
    city_data.set_index("city")["GMV"]
)

st.markdown("---")

st.header("⏰ Hourly Order Trends")

hourly = (
    delivered.groupby("hour")["order_id"]
    .count()
    .reindex(range(24), fill_value=0)
)

st.bar_chart(hourly)
st.markdown("---")

st.header("📅 Weekly Order Trends")

delivered["week"] = (
    (delivered["created_at_ist"].dt.normalize() - launch_date).dt.days // 7 + 1
)

weekly = (
    delivered[delivered["week"].between(1, 8)]
    .groupby("week")["order_id"]
    .count()
    .reindex(range(1, 9), fill_value=0)
)

weekly.index = [f"Week {i}" for i in weekly.index]
st.line_chart(weekly)

st.markdown("---")

st.header("🧪 Experiment Group Performance")

experiment_summary = (
    delivered.groupby("experiment_group")
    .agg(
        total_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        customers=("customer_id", "nunique")
    )
    .reset_index()
)

st.dataframe(experiment_summary, use_container_width=True)

st.markdown("---")

st.header("📋 Order Details")

st.write(f"Showing {len(filtered):,} filtered records.")

st.dataframe(
    filtered.head(1000),
    use_container_width=True
)

st.caption(
    "Zippto Night Owl | Data Analytics Project | 2026"
)
