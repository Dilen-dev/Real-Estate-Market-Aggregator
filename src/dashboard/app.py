import os
import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import sys

# Append parent dir to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from database.connection import get_db_connection

# Page configuration
st.set_page_config(
    page_title="South African Real Estate Aggregator",
    page_icon="🇿🇦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom styling for premium look
st.markdown("""
<style>
    .main {
        background-color: #f8fafc;
    }
    .metric-card {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        border: 1px solid #e2e8f0;
        text-align: center;
    }
    .metric-value {
        font-size: 28px;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 4px;
    }
    .metric-label {
        font-size: 14px;
        font-weight: 500;
        color: #64748b;
    }
    .badge-undervalued {
        background-color: #d1fae5;
        color: #065f46;
        padding: 4px 8px;
        border-radius: 9999px;
        font-size: 12px;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

def load_data():
    """Loads all tables from Gold DuckDB layer."""
    if not os.path.exists(config.DB_PATH):
        return None, None, None
        
    conn = get_db_connection()
    try:
        # Load listings
        df_listings = conn.execute("""
            SELECT *, 
                   CASE 
                       WHEN is_undervalued THEN 'Undervalued'
                       WHEN is_stale THEN 'Stale (60+ days)'
                       ELSE 'Normal'
                   END as status
            FROM gold_listings
        """).fetch_df()
        
        # Load suburb trends
        df_trends = conn.execute("SELECT * FROM gold_suburb_trends").fetch_df()
        
        # Load school correlation
        df_schools = conn.execute("SELECT * FROM gold_school_correlation").fetch_df()
        
        return df_listings, df_trends, df_schools
    except Exception as e:
        st.error(f"Error reading database: {e}")
        return None, None, None
    finally:
        conn.close()

# Load DB data
df_listings, df_trends, df_schools = load_data()

# ----------------- UI HEADER -----------------
st.title("🇿🇦 South African Real Estate Market Aggregator")
st.markdown("Analyzing market listings from **Property24** & **Private Property** to find undervalued investments, spatial trends, and school correlations.")

# Check database existence
if df_listings is None or df_listings.empty:
    st.warning("⚠️ **Database Empty or Pipeline Not Run**")
    st.info("Please run the ingestion pipeline to populate the local DuckDB database before using this dashboard.")
    st.code("python orchestrator.py", language="bash")
    st.stop()

# ----------------- SIDEBAR FILTERS -----------------
st.sidebar.header("Filter Listings")

# Filter by Suburb / City
cities = sorted(df_listings["suburb"].unique())
selected_suburbs = st.sidebar.multiselect("Select Suburbs", options=cities, default=cities)

# Filter by Beds
bed_options = sorted(df_listings["beds"].unique())
selected_beds = st.sidebar.multiselect("Bedrooms", options=bed_options, default=bed_options)

# Filter by Price (ZAR)
min_price = float(df_listings["price"].min())
max_price = float(df_listings["price"].max())
price_range = st.sidebar.slider(
    "Price Range (ZAR)",
    min_value=min_price,
    max_value=max_price,
    value=(min_price, max_price),
    format="R %d"
)

# Apply filters
df_filtered = df_listings[
    (df_listings["suburb"].isin(selected_suburbs)) &
    (df_listings["beds"].isin(selected_beds)) &
    (df_listings["price"] >= price_range[0]) &
    (df_listings["price"] <= price_range[1])
]

# ----------------- KEY METRICS ROW -----------------
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">{len(df_filtered):,}</div>
        <div class="metric-label">Filtered Listings</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    avg_price = df_filtered["price"].mean()
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">R {avg_price:,.0f}</div>
        <div class="metric-label">Average Price</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    # Average Price/m2
    avg_price_m2 = df_filtered["price_per_m2"].mean()
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">R {avg_price_m2:,.0f} / m²</div>
        <div class="metric-label">Avg Price per m²</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    undervalued_count = len(df_filtered[df_filtered["is_undervalued"]])
    undervalued_pct = (undervalued_count / len(df_filtered)) * 100 if len(df_filtered) > 0 else 0
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">{undervalued_count} ({undervalued_pct:.1f}%)</div>
        <div class="metric-label">Undervalued Listings (&lt; 0.85 Index)</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------- MAP & OFF-MARKET ALERTS -----------------
st.header("📍 Property Location & Investment Status Map")

if not df_filtered.empty:
    # Use Plotly Mapbox for rich visualizations
    fig_map = px.scatter_mapbox(
        df_filtered,
        lat="latitude",
        lon="longitude",
        color="status",
        size="price",
        color_discrete_map={
            "Undervalued": "#10B981",        # Emerald green
            "Normal": "#3B82F6",             # Blue
            "Stale (60+ days)": "#F59E0B"   # Amber
        },
        hover_name="title",
        hover_data={
            "price": ":R,.0f",
            "size_m2": True,
            "beds": True,
            "days_on_market": True,
            "address": True
        },
        zoom=10,
        height=600,
        mapbox_style="carto-positron"
    )
    fig_map.update_layout(margin={"r":0,"t":0,"l":0,"b":0})
    st.plotly_chart(fig_map, use_container_width=True)
else:
    st.warning("No listings match the current filters.")

st.markdown("---")

# ----------------- SUBURB ANALYTICS & APPRECIATION -----------------
left_col, right_col = st.columns(2)

with left_col:
    st.header("📈 Price per m² trends by Suburb")
    if not df_filtered.empty:
        suburb_price = df_filtered.groupby("suburb")["price_per_m2"].mean().reset_index().sort_values(by="price_per_m2", ascending=False)
        fig_suburb = px.bar(
            suburb_price,
            x="price_per_m2",
            y="suburb",
            orientation='h',
            labels={"price_per_m2": "Avg Price per m² (ZAR)", "suburb": "Suburb"},
            color="price_per_m2",
            color_continuous_scale="Viridis",
            height=400
        )
        st.plotly_chart(fig_suburb, use_container_width=True)
    else:
        st.write("No data available.")

with right_col:
    st.header("🎓 School Proximity & Rating Impact")
    # Correlation plot: School distance and rating vs Price/m2
    if not df_filtered.empty:
        fig_school = px.scatter(
            df_filtered,
            x="school_rating",
            y="price_per_m2",
            size="price",
            color="school_distance_km",
            color_continuous_scale="Reds_r",
            labels={
                "school_rating": "Local School Rating Index (1-10)",
                "price_per_m2": "Price per m² (ZAR)",
                "school_distance_km": "Dist to School (km)"
            },
            hover_name="address",
            height=400
        )
        st.plotly_chart(fig_school, use_container_width=True)
    else:
        st.write("No data available.")

st.markdown("---")

# ----------------- UNDERVALUED DEALS TABLE -----------------
st.header("💎 Hot Deals: Top Undervalued Properties")
st.markdown("Properties listed below are priced at least **15% cheaper** (Valuation Index ≤ 0.85) than their respective neighborhood's average for the same bedroom configuration.")

# Filter undervalued properties
df_deals = df_filtered[df_filtered["is_undervalued"]].copy()

if not df_deals.empty:
    # Sort by best deal (lowest index)
    df_deals = df_deals.sort_values(by="valuation_index")
    
    # Format columns for display
    df_deals_display = pd.DataFrame()
    df_deals_display["Suburb"] = df_deals["suburb"]
    df_deals_display["Address"] = df_deals["address"]
    df_deals_display["Beds/Baths"] = df_deals["beds"].astype(str) + " Bed / " + df_deals["baths"].astype(str) + " Bath"
    df_deals_display["Size (m²)"] = df_deals["size_m2"].apply(lambda x: f"{x:,.0f} m²" if pd.notnull(x) else "N/A")
    df_deals_display["Listed Price"] = df_deals["price"].apply(lambda x: f"R {x:,.0f}")
    df_deals_display["Price / m²"] = df_deals["price_per_m2"].apply(lambda x: f"R {x:,.0f}/m²" if pd.notnull(x) else "N/A")
    df_deals_display["Valuation Index"] = df_deals["valuation_index"].apply(lambda x: f"{x:.2f} ({int((1-x)*100)}% Cheaper)")
    df_deals_display["Age (Days)"] = df_deals["days_on_market"]
    df_deals_display["Sources"] = df_deals["sources"].apply(lambda x: ", ".join(x))
    
    st.dataframe(df_deals_display, use_container_width=True, hide_index=True)
else:
    st.success("No undervalued deals found under the current filter criteria.")

# ----------------- PIPELINE MONITOR & INTEGRITY -----------------
st.markdown("---")
with st.expander("📊 Data Pipeline Integrity & System Logs"):
    if not df_filtered.empty:
        # Check source breakdown
        source_list = []
        for src_list in df_listings["sources"]:
            source_list.extend(src_list)
        source_series = pd.Series(source_list)
        
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Ingestion Source Coverage**")
            st.write(source_series.value_counts())
        with c2:
            st.markdown("**Duplicate Merging Statistics**")
            dup_count = len(df_listings[df_listings["sources"].apply(len) > 1])
            st.metric("Overlap Listings (Listed on both P24 & PP)", f"{dup_count} properties")
        with c3:
            st.markdown("**Stale Inventory Ratio**")
            stale_total = len(df_listings[df_listings["is_stale"]])
            stale_pct = (stale_total / len(df_listings)) * 100
            st.metric("Stale Listings (60+ days)", f"{stale_total} properties", f"{stale_pct:.1f}% of market")
