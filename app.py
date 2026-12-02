from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "cleaned_superstore.csv"

st.set_page_config(page_title="Retail Sales Executive Dashboard", page_icon="📊", layout="wide")

# Custom styling
st.markdown("""
<style>
.main {background-color: #f7f9fc;}
div[data-testid="stMetric"] {
    background: white; padding: 16px; border-radius: 12px;
    border: 1px solid #e7ebf2;
}
[data-testid="stSidebar"] {background-color: #eef3fa;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data(file_path: str):
    """Load the cleaned dataset and cache it between reruns."""
    df = pd.read_csv(file_path, parse_dates=["Order Date"])
    return df

st.title("📊 Retail Sales Executive Dashboard")
st.caption("Executive overview of sales, profitability, products and regional performance.")

if not DATA_FILE.exists():
    st.error("Cleaned dataset not found. First run: python clean_data.py")
    st.info("Put the downloaded original CSV in the data/ folder using the filename: Sample - Superstore.csv")
    st.stop()

df = load_data(str(DATA_FILE))

# Sidebar filters (3+)
st.sidebar.header("Dashboard Filters")
min_date = df["Order Date"].min().date()
max_date = df["Order Date"].max().date()
date_range = st.sidebar.date_input("Order date range", value=(min_date, max_date),
                                   min_value=min_date, max_value=max_date)
regions = sorted(df["Region"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect("Region", regions, default=regions)
categories = sorted(df["Category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect("Category", categories, default=categories)
segments = sorted(df["Segment"].dropna().unique().tolist())
selected_segments = st.sidebar.multiselect("Customer segment", segments, default=segments)

if len(date_range) == 2:
    start_date, end_date = date_range
    filtered = df[
        (df["Order Date"].dt.date >= start_date) &
        (df["Order Date"].dt.date <= end_date) &
        (df["Region"].isin(selected_regions)) &
        (df["Category"].isin(selected_categories)) &
        (df["Segment"].isin(selected_segments))
    ].copy()
else:
    filtered = df.iloc[0:0].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Change one or more filters to see results.")
    st.stop()

# KPIs
total_sales = filtered["Sales"].sum()
total_profit = filtered["Profit"].sum()
orders = filtered["Order ID"].nunique()
quantity = filtered["Quantity"].sum()
profit_margin = (total_profit / total_sales * 100) if total_sales else 0
avg_order_value = total_sales / orders if orders else 0

# Compare with previous period of equal length for KPI deltas
period_days = max((end_date - start_date).days + 1, 1)
previous_start = pd.Timestamp(start_date) - pd.Timedelta(days=period_days)
previous_end = pd.Timestamp(start_date) - pd.Timedelta(days=1)
previous = df[
    (df["Order Date"].dt.date >= previous_start.date()) &
    (df["Order Date"].dt.date <= previous_end.date()) &
    (df["Region"].isin(selected_regions)) &
    (df["Category"].isin(selected_categories)) &
    (df["Segment"].isin(selected_segments))
]
previous_sales = previous["Sales"].sum()
sales_delta = ((total_sales - previous_sales) / previous_sales * 100) if previous_sales else None

st.subheader("Key Performance Indicators")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Sales", f"${total_sales:,.0f}", f"{sales_delta:+.1f}% vs previous period" if sales_delta is not None else "No prior-period data")
c2.metric("Total Profit", f"${total_profit:,.0f}")
c3.metric("Orders", f"{orders:,}")
c4.metric("Profit Margin", f"{profit_margin:.1f}%")
c5.metric("Average Order Value", f"${avg_order_value:,.2f}")

st.divider()

# Visual 1: monthly sales trend
st.subheader("1. Sales Trend Over Time")
trend = filtered.set_index("Order Date").resample("MS")["Sales"].sum().reset_index()
fig_trend = px.line(trend, x="Order Date", y="Sales", markers=True,
                    title="Monthly Sales", template="plotly_white")
st.plotly_chart(fig_trend, use_container_width=True)

# Visual 2: category comparison
left, right = st.columns(2)
with left:
    st.subheader("2. Sales by Category")
    category_data = filtered.groupby("Category", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
    fig_cat = px.bar(category_data, x="Category", y="Sales", color="Category",
                     title="Revenue by Product Category", template="plotly_white")
    st.plotly_chart(fig_cat, use_container_width=True)

# Visual 3: regional profit comparison
with right:
    st.subheader("3. Profit by Region")
    region_data = filtered.groupby("Region", as_index=False)["Profit"].sum().sort_values("Profit", ascending=False)
    fig_region = px.bar(region_data, x="Region", y="Profit", color="Region",
                        title="Profit Contribution by Region", template="plotly_white")
    st.plotly_chart(fig_region, use_container_width=True)

# Visual 4: relationship / drilldown
st.subheader("4. Product Performance Drilldown")
product_level = st.selectbox("Choose product level", ["Category", "Sub-Category", "Product Name"])
product_metric = st.radio("Compare using", ["Sales", "Profit"], horizontal=True)
product_data = filtered.groupby(product_level, as_index=False)[product_metric].sum()
product_data = product_data.sort_values(product_metric, ascending=False).head(15)
fig_product = px.bar(product_data, x=product_metric, y=product_level, orientation="h",
                     color=product_metric, title=f"Top 15 {product_level} by {product_metric}",
                     template="plotly_white")
st.plotly_chart(fig_product, use_container_width=True)

# Automated insight callout
best_category = category_data.sort_values("Sales", ascending=False).iloc[0]
best_region = region_data.sort_values("Profit", ascending=False).iloc[0]
loss_regions = region_data[region_data["Profit"] < 0]["Region"].tolist()
st.subheader("💡 Automated Business Insights")
st.info(
    f"The strongest category by sales is **{best_category['Category']}** "
    f"(${best_category['Sales']:,.0f}). The most profitable region is "
    f"**{best_region['Region']}** (${best_region['Profit']:,.0f}). "
    + (f"Attention: these regions have negative profit: {', '.join(loss_regions)}."
       if loss_regions else "All selected regions are profitable in the current filter.")
)

# Filtered CSV download
st.subheader("Download Filtered Data")
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered CSV", data=csv,
                   file_name="filtered_retail_sales.csv", mime="text/csv")

with st.expander("View filtered data"):
    st.dataframe(filtered, use_container_width=True)
