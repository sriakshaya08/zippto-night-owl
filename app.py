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


# -------------------- LOAD DATA --------------------

@st.cache_data
def load_data():

    files = sorted(glob.glob("orders_part_*.csv"))

    if not files:
        raise FileNotFoundError("Order CSV files were not found.")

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


# -------------------- DATE AND PERIOD --------------------

launch_date = pd.Timestamp("2026-09-28")

orders["hour"] = orders["created_at_ist"].dt.hour
orders["date"] = orders["created_at_ist"].dt.date

orders["period"] = orders["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

orders["week"] = (
    (orders["created_at_ist"].dt.normalize() - launch_date).dt.days // 7 + 1
)

orders = orders[
    orders["created_at_ist"] >= launch_date
].copy()


# -------------------- SIDEBAR FILTERS --------------------

st.sidebar.header("Dashboard Filters")

cities = ["All"] + sorted(
    orders["city"].dropna().unique().tolist()
)

selected_city = st.sidebar.selectbox("City", cities)

periods = ["All", "Day", "Night"]
selected_period = st.sidebar.selectbox("Period", periods)

weeks = ["All"] + sorted(
    orders["week"].dropna().unique().astype(int).tolist()
)

selected_week = st.sidebar.selectbox("Week", weeks)

groups = ["All"] + sorted(
    orders["experiment_group"].dropna().unique().tolist()
)

selected_group = st.sidebar.selectbox(
    "Experiment Group", groups
)


# -------------------- APPLY FILTERS --------------------

filtered = orders.copy()

if selected_city != "All":
    filtered = filtered[
        filtered["city"] == selected_city
    ]

if selected_period != "All":
    filtered = filtered[
        filtered["period"] == selected_period
    ]

if selected_week != "All":
    filtered = filtered[
        filtered["week"] == selected_week
    ]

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


# -------------------- COST AND MARGIN --------------------

rider_cost_map = rider_cost.set_index("hour")[
    "rider_cost_per_order"
]

delivered["rider_cost"] = delivered["hour"].map(
    rider_cost_map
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


# -------------------- NIGHT STORE COST --------------------

night_orders = delivered[
    delivered["period"] == "Night"
].copy()

day_orders = delivered[
    delivered["period"] == "Day"
].copy()

night_stores = stores[
    stores["night_enabled"] == True
].copy()

if selected_city != "All":
    night_stores = night_stores[
        night_stores["city"] == selected_city
    ]

calendar_nights = 56 if selected_week == "All" else 7

full_store_cost = (
    len(night_stores)
    * calendar_nights
    * costs["night_store_cost_per_store_per_night_inr"]
)

night_store_cost = 0

if selected_period != "Day":

    if selected_group == "All":
        night_store_cost = full_store_cost

    else:

        all_night = orders[
            (orders["period"] == "Night")
            & (orders["status"] == "DELIVERED")
        ].copy()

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


# -------------------- BUSINESS METRICS --------------------

total_orders = len(delivered)

gross_gmv = delivered["gmv"].sum()

refunded_gmv = abs(refunds["gmv"].sum())

net_gmv = gross_gmv - refunded_gmv

aov = (
    gross_gmv / total_orders
    if total_orders else 0
)

variable_margin = delivered["variable_margin"].sum()

contribution_margin = (
    variable_margin - night_store_cost
)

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

night_customers = night_orders.groupby(
    "customer_id"
).size()

repeat_rate = (
    (night_customers >= 2).sum()
    / len(night_customers) * 100
    if len(night_customers) else 0
)


# -------------------- BUSINESS OVERVIEW --------------------

st.markdown("---")
st.header("📊 Business Overview")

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


# -------------------- KEY BUSINESS INSIGHT --------------------

st.header("💡 Key Business Insight")

st.success(
    "Day orders generate a positive contribution margin of ₹97.17 per order."
)

st.error(
    "Night orders are loss-making, with a contribution margin of -₹21.52 per order."
)

st.info(
    "Night orders have an 85.72% repeat rate and 80.31% on-time delivery, "
    "but their 3.71% refund rate is higher than the day's 1.66%."
)


# -------------------- DAY VS NIGHT --------------------

st.markdown("---")
st.header("🌞 Day vs 🌙 Night Performance")

st.caption(
    "Overall performance since launch, based on the verified analysis."
)

comparison = pd.DataFrame({
    "Period": ["Day", "Night"],
    "Orders": [144383, 29343],
    "AOV": ["₹575.30", "₹475.08"],
    "On-Time Delivery": ["66.58%", "80.31%"],
    "Contribution Margin / Order": ["₹97.17", "-₹21.52"],
    "Refund Rate": ["1.66%", "3.71%"]
})

st.dataframe(
    comparison,
    use_container_width=True,
    hide_index=True
)

col1, col2 = st.columns(2)

with col1:
    st.subheader("Orders by Period")

    period_orders = (
        delivered.groupby("period")["order_id"]
        .count()
        .reindex(["Day", "Night"], fill_value=0)
    )

    st.bar_chart(period_orders)

with col2:
    st.subheader("Average Order Value")

    period_aov = (
        delivered.groupby("period")["gmv"]
        .mean()
        .reindex(["Day", "Night"])
    )

    st.bar_chart(period_aov)

st.markdown("---")


# -------------------- CITY PERFORMANCE --------------------

st.header("🏙️ City Performance")

city_data = delivered.groupby("city").agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum"),
    AOV=("gmv", "mean"),
    Variable_Margin=("variable_margin", "sum")
).reset_index()

city_data["GMV_Lakhs"] = city_data["GMV"] / 100000

st.dataframe(
    city_data.drop(columns=["GMV_Lakhs"]),
    use_container_width=True,
    hide_index=True
)

st.subheader("Gross GMV by City (₹ Lakhs)")

st.bar_chart(
    city_data.set_index("city")[["GMV_Lakhs"]]
)

st.markdown("---")


# -------------------- HOURLY TRENDS --------------------

st.header("⏰ Hourly Order Trends")

hourly = (
    delivered.groupby("hour")["order_id"]
    .count()
    .reindex(range(24), fill_value=0)
)

st.bar_chart(hourly)

st.markdown("---")


# -------------------- WEEKLY TRENDS --------------------

st.header("📅 Weekly Order Trends")

weekly = (
    delivered[
        delivered["week"].between(1, 8)
    ]
    .groupby("week")["order_id"]
    .count()
    .reindex(range(1, 9), fill_value=0)
)

weekly.index = [
    f"Week {i}" for i in weekly.index
]

st.line_chart(weekly)

st.markdown("---")


# -------------------- EXPERIMENT PERFORMANCE --------------------

st.header("🧪 Experiment Group Performance")

st.caption(
    "Overall experiment results since launch. "
    "These figures do not change with dashboard filters."
)

experiment_summary = pd.DataFrame({
    "Group": ["Control", "Free Delivery"],
    "Assigned Users": [20902, 21098],
    "Night Orders": [13589, 15754],
    "Night Orders per User": [0.6501, 0.7467],
    "Conversion Rate": ["89.46%", "89.50%"],
    "AOV": ["₹558.15", "₹558.59"]
})

st.dataframe(
    experiment_summary,
    use_container_width=True,
    hide_index=True
)

st.success(
    "Free delivery increased night orders per assigned user by 14.85%."
)

st.info(
    "The increase was statistically significant, but the effect declined "
    "over the eight-week experiment."
)

st.markdown("---")


# -------------------- ORDER DETAILS --------------------

st.header("📋 Order Details")

st.write(
    f"Showing {len(filtered):,} filtered records."
)

st.dataframe(
    filtered.head(1000),
    use_container_width=True
)

st.caption(
    "Zippto Night Owl | Data Analytics Project | 2026"
)

st.markdown("---")


# -------------------- BUSINESS RECOMMENDATION --------------------

st.header("📌 Business Recommendation")

st.warning(
    "Do not continue blanket free delivery for night orders. "
    "Night delivery currently loses ₹21.52 per order."
)

st.write("""
- Continue night delivery selectively in profitable locations.
- Prioritize Bengaluru, which is closest to break-even.
- Review night operations in Hyderabad and Gurugram.
- Replace blanket free delivery with targeted promotions.
- Monitor night refunds and contribution margin weekly.
""")
