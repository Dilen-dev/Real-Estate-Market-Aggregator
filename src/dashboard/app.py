import os
import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import sys

# Append root and src dirs to path for imports
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(root_dir)
sys.path.append(os.path.join(root_dir, "src"))
import config
from database.connection import get_db_connection

# Page configuration
st.set_page_config(
    page_title="South African Real Estate Aggregator",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS styling
st.markdown("""
<style>
    .main {
        background-color: #f8fafc;
    }
    .metric-card {
        background-color: #ffffff;
        padding: 16px;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.02);
        border: 1px solid #e2e8f0;
        text-align: center;
        transition: transform 0.2s;
        height: 130px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        overflow: hidden;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05);
    }
    .metric-value {
        font-size: 22px;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 4px;
        white-space: nowrap;
    }
    .metric-label {
        font-size: 11px;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        line-height: 1.2;
    }
    .calculator-container {
        background-color: #f1f5f9;
        padding: 20px;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
    }
    .section-header {
        font-weight: 700;
        color: #1e293b;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 8px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- DATA LOADING -----------------
def load_data():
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

df_listings, df_trends, df_schools = load_data()

# ----------------- APP HEADER -----------------
st.title("🇿🇦 South African Property Aggregator & Deal Finder")
st.markdown("Comparing real estate listings across **Property24** and **Private Property** to uncover market inefficiencies.")

if df_listings is None or df_listings.empty:
    st.warning("⚠️ **Local Database is Empty**")
    st.info("The aggregator database does not contain any properties yet. Please execute the pipeline orchestrator to run mock generators or live scrapers:")
    st.code("python orchestrator.py --mock", language="bash")
    st.stop()

# ----------------- SIDEBAR FILTERS -----------------
st.sidebar.image("https://www.gov.za/sites/default/files/images/brand_southafrica.png", width=100)
st.sidebar.header("🗺️ Filter Listings")

# Region Filter (Province mapping)
suburb_to_province = {}
for province, subs in config.TARGET_SUBURBS.items():
    for s in subs:
        suburb_to_province[s["name"]] = province

df_listings["province"] = df_listings["suburb"].map(suburb_to_province)

selected_provinces = st.sidebar.multiselect(
    "Select Region",
    options=df_listings["province"].dropna().unique(),
    default=df_listings["province"].dropna().unique()
)

# Dynamic suburb filter based on selected provinces
available_suburbs = df_listings[df_listings["province"].isin(selected_provinces)]["suburb"].unique()
selected_suburbs = st.sidebar.multiselect(
    "Select Suburbs",
    options=sorted(available_suburbs),
    default=sorted(available_suburbs)
)

# Bedroom Filter
bed_options = sorted(df_listings["beds"].unique())
selected_beds = st.sidebar.multiselect(
    "Number of Bedrooms",
    options=bed_options,
    default=bed_options
)

# Price Range Slider
min_price = float(df_listings["price"].min())
max_price = float(df_listings["price"].max())
price_range = st.sidebar.slider(
    "Price Range (ZAR)",
    min_value=min_price,
    max_value=max_price,
    value=(min_price, max_price),
    format="R %d"
)

# Filtering logic
df_filtered = df_listings[
    (df_listings["province"].isin(selected_provinces)) &
    (df_listings["suburb"].isin(selected_suburbs)) &
    (df_listings["beds"].isin(selected_beds)) &
    (df_listings["price"] >= price_range[0]) &
    (df_listings["price"] <= price_range[1])
]

# ----------------- TABS CREATION -----------------
tab1, tab2, tab3, tab4 = st.tabs([
    "🗺️ Map & Property Search", 
    "💎 Investment Deals & ROI Calculator", 
    "📊 Market Insights & Schools", 
    "⚙️ Data Pipeline Health"
])

# -------------------------------------------------------------
# TAB 1: MAP & PROPERTY SEARCH
# -------------------------------------------------------------
with tab1:
    # Top level metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"<div class='metric-card'><div class='metric-value'>{len(df_filtered):,}</div><div class='metric-label'>Properties Found</div></div>", unsafe_allow_html=True)
    with col2:
        avg_price = df_filtered["price"].mean() if not df_filtered.empty else 0
        st.markdown(f"<div class='metric-card'><div class='metric-value'>R {avg_price:,.0f}</div><div class='metric-label'>Avg Asking Price</div></div>", unsafe_allow_html=True)
    with col3:
        avg_price_m2 = df_filtered["price_per_m2"].mean() if not df_filtered.empty else 0
        st.markdown(f"<div class='metric-card'><div class='metric-value'>R {avg_price_m2:,.0f}/m²</div><div class='metric-label'>Avg Price / m²</div></div>", unsafe_allow_html=True)
    with col4:
        stale_pct = (df_filtered["is_stale"].sum() / len(df_filtered)) * 100 if len(df_filtered) > 0 else 0
        st.markdown(f"<div class='metric-card'><div class='metric-value'>{stale_pct:.1f}%</div><div class='metric-label'>Stale Listings Ratio</div></div>", unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Map container
    if not df_filtered.empty:
        st.subheader("📍 Geolocation Search & Listing Status")
        st.caption("Circles are sized by property asking price and colored by valuation status. Scroll to zoom, hover to inspect details.")
        
        # Dynamic centering and zoom calculation
        lat_center = df_filtered["latitude"].mean()
        lon_center = df_filtered["longitude"].mean()
        
        # Determine if we have multiple cities (WC vs GP) which are ~1400km apart
        unique_provinces = df_filtered["province"].unique()
        zoom_level = 5.2 if len(unique_provinces) > 1 else 11.2
        
        fig_map = px.scatter_mapbox(
            df_filtered,
            lat="latitude",
            lon="longitude",
            color="status",
            size="price",
            color_discrete_map={
                "Undervalued": "#10B981",       # Emerald Green
                "Normal": "#3B82F6",            # Blue
                "Stale (60+ days)": "#F59E0B"  # Amber
            },
            hover_name="title",
            hover_data={
                "price": ":R,.0f",
                "size_m2": True,
                "beds": True,
                "days_on_market": True,
                "address": True
            },
            zoom=zoom_level,
            center={"lat": lat_center, "lon": lon_center},
            height=550,
            mapbox_style="carto-positron"
        )
        fig_map.update_layout(margin={"r":0,"t":0,"l":0,"b":0}, legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01))
        st.plotly_chart(fig_map, use_container_width=True)
        
        # Filterable Listings Table
        st.subheader("📋 Search Results Table")
        df_search = df_filtered.copy()
        df_search_display = pd.DataFrame()
        df_search_display["Title"] = df_search["title"]
        df_search_display["Suburb"] = df_search["suburb"]
        df_search_display["Price"] = df_search["price"].apply(lambda x: f"R {x:,.0f}")
        df_search_display["Beds"] = df_search["beds"]
        df_search_display["Baths"] = df_search["baths"]
        df_search_display["Size (m²)"] = df_search["size_m2"].apply(lambda x: f"{x:,.0f} m²" if pd.notnull(x) else "N/A")
        df_search_display["Market Status"] = df_search["status"]
        df_search_display["Days Online"] = df_search["days_on_market"]
        df_search_display["Aggregated Sources"] = df_search["sources"].apply(lambda x: ", ".join(x))
        
        st.dataframe(df_search_display, use_container_width=True, hide_index=True)
        
    else:
        st.warning("No listings match the current sidebar filter settings.")

# -------------------------------------------------------------
# TAB 2: INVESTMENT DEALS & ROI CALCULATOR
# -------------------------------------------------------------
with tab2:
    st.subheader("💎 Bargain Listings (Valuation Index ≤ 0.85)")
    st.markdown("""
        These properties are listed at **at least a 15% discount** relative to the average price per square meter 
        for properties with the *same bedroom count* in the *same suburb*. 
        
        *Example: A Valuation Index of 0.80 means the listing is priced 20% cheaper than neighborhood averages.*
    """)
    
    df_deals = df_filtered[df_filtered["is_undervalued"]].copy()
    
    if not df_deals.empty:
        # Sort by lowest valuation index (the biggest discount)
        df_deals = df_deals.sort_values(by="valuation_index")
        
        df_deals_display = pd.DataFrame()
        df_deals_display["Suburb"] = df_deals["suburb"]
        df_deals_display["Address"] = df_deals["address"]
        df_deals_display["Layout"] = df_deals["beds"].astype(str) + " Bed / " + df_deals["baths"].astype(str) + " Bath"
        df_deals_display["Size"] = df_deals["size_m2"].apply(lambda x: f"{x:,.0f} m²" if pd.notnull(x) else "N/A")
        df_deals_display["Price"] = df_deals["price"].apply(lambda x: f"R {x:,.0f}")
        df_deals_display["Price / m²"] = df_deals["price_per_m2"].apply(lambda x: f"R {x:,.0f}/m²" if pd.notnull(x) else "N/A")
        df_deals_display["Discount Index"] = df_deals["valuation_index"].apply(lambda x: f"{x:.2f} ({int((1-x)*100)}% Discount)")
        df_deals_display["Days on Market"] = df_deals["days_on_market"]
        df_deals_display["Found On"] = df_deals["sources"].apply(lambda x: " & ".join(x))
        
        st.dataframe(df_deals_display, use_container_width=True, hide_index=True)
        
        # Interactive Investment Calculator Section
        st.markdown("<br>", unsafe_allow_html=True)
        st.subheader("🧮 South African Bond & Rental Yield Calculator")
        st.markdown("Select an undervalued property from the dropdown below to calculate purchase costs, bond repayments, and projected rental yields.")
        
        # Select property options
        prop_options = {}
        for idx, row in df_deals.iterrows():
            prop_options[f"R {row['price']:,} - {row['beds']} Bed in {row['suburb']} ({row['address']})"] = row
            
        selected_prop_label = st.selectbox("Select Property for ROI Analysis", options=list(prop_options.keys()))
        
        if selected_prop_label:
            prop = prop_options[selected_prop_label]
            price = prop["price"]
            
            # Sub-columns for inputs and outputs
            calc_col1, calc_col2 = st.columns(2)
            
            with calc_col1:
                st.markdown("<div class='calculator-container'>", unsafe_allow_html=True)
                st.markdown("<div class='section-header'>Loan & Capital Settings</div>", unsafe_allow_html=True)
                
                # Deposit Input
                deposit_pct = st.slider("Deposit Percent (%)", min_value=0, max_value=50, value=10, step=5)
                deposit_amount = price * (deposit_pct / 100)
                loan_amount = price - deposit_amount
                
                # South Africa lending rate (currently around 11.75%)
                interest_rate = st.number_input("Annual Interest Rate (Prime is ~11.75%)", min_value=5.0, max_value=20.0, value=11.75, step=0.25)
                bond_term = st.selectbox("Bond Term (Years)", options=[15, 20, 30], index=1)
                
                # Monthly Rent Input (auto-filled with a conservative 0.7% of price estimate)
                estimated_rent = price * 0.007
                monthly_rent = st.number_input("Expected Monthly Rental Income (ZAR)", min_value=1000.0, max_value=100000.0, value=round(estimated_rent, -2))
                st.markdown("</div>", unsafe_allow_html=True)
                
            with calc_col2:
                # Calculations
                r = (interest_rate / 100) / 12
                n = bond_term * 12
                
                # Bond repayment formula
                if r > 0:
                    monthly_repayment = loan_amount * (r * (1 + r)**n) / ((1 + r)**n - 1)
                else:
                    monthly_repayment = loan_amount / n
                    
                # Approximate South African Transfer Duty (2026 guidelines simplified)
                if price <= 1100000:
                    transfer_duty = 0.0
                elif price <= 1512500:
                    transfer_duty = (price - 1100000) * 0.03
                elif price <= 2117500:
                    transfer_duty = 12375 + (price - 1512500) * 0.06
                else:
                    transfer_duty = 48675 + (price - 2117500) * 0.08
                    
                gross_annual_yield = (monthly_rent * 12 / price) * 100
                net_monthly_cashflow = monthly_rent - monthly_repayment
                
                st.markdown("<div class='calculator-container'>", unsafe_allow_html=True)
                st.markdown("<div class='section-header'>Calculated Estimates</div>", unsafe_allow_html=True)
                
                out1, out2 = st.columns(2)
                with out1:
                    st.metric("Required Cash Deposit", f"R {deposit_amount:,.0f}", f"{deposit_pct}% of price")
                    st.metric("Estimated Transfer Duty", f"R {transfer_duty:,.0f}", "Paid to SARS")
                    st.metric("Estimated Monthly Bond", f"R {monthly_repayment:,.0f}", f"Over {bond_term} Years")
                with out2:
                    st.metric("Gross Rental Yield", f"{gross_annual_yield:.2f}%", "Annual")
                    st.metric("Net Cashflow (Before Levies)", f"R {net_monthly_cashflow:,.0f}", "Rent minus Bond")
                    
                    # Highlight yield quality
                    if gross_annual_yield >= 8.5:
                        st.success("🟢 Excellent Rental Yield opportunity! (>8.5%)")
                    elif gross_annual_yield >= 6.0:
                        st.info("🔵 Moderate Yield (6.0% - 8.5%)")
                    else:
                        st.warning("🟡 Low Rental Yield. Focus on capital growth.")
                st.markdown("</div>", unsafe_allow_html=True)
                
    else:
        st.success("No undervalued deals match the current filters. Expand your filters (e.g. price, suburbs) to find more deals.")

# -------------------------------------------------------------
# TAB 3: MARKET INSIGHTS & SCHOOLS
# -------------------------------------------------------------
with tab3:
    st.subheader("📊 Analytical Trends & Suburb Profiles")
    
    analytics_col1, analytics_col2 = st.columns(2)
    
    with analytics_col1:
        st.subheader("Price Comparison per Suburb")
        if not df_filtered.empty:
            suburb_stats = df_filtered.groupby("suburb")["price_per_m2"].mean().reset_index().sort_values(by="price_per_m2", ascending=False)
            fig_sub = px.bar(
                suburb_stats,
                x="price_per_m2",
                y="suburb",
                orientation="h",
                color="price_per_m2",
                color_continuous_scale="Viridis",
                labels={"price_per_m2": "Average Price per m² (ZAR)", "suburb": "Suburb"},
                height=350
            )
            fig_sub.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_sub, use_container_width=True)
            
    with analytics_col2:
        st.subheader("Appreciation & Proximity to Top Schools")
        if not df_filtered.empty:
            fig_sc = px.scatter(
                df_filtered,
                x="school_rating",
                y="price_per_m2",
                size="price",
                color="school_distance_km",
                color_continuous_scale="Tealgrn_r",
                labels={
                    "school_rating": "School Rating Index (1-10)",
                    "price_per_m2": "Price per m² (ZAR)",
                    "school_distance_km": "Distance to School (km)"
                },
                hover_name="suburb",
                height=350
            )
            st.plotly_chart(fig_sc, use_container_width=True)
            
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Bottom analysis: Price Distribution by Bedroom count
    st.subheader("🏠 Size & Layout Pricing Structures")
    if not df_filtered.empty:
        fig_box = px.box(
            df_filtered,
            x="beds",
            y="price",
            color="province",
            labels={"beds": "Bedroom Count", "price": "Asking Price (ZAR)"},
            title="Asking Price Distribution by Bedroom Count and Province",
            height=400
        )
        st.plotly_chart(fig_box, use_container_width=True)

# -------------------------------------------------------------
# TAB 4: DATA PIPELINE HEALTH
# -------------------------------------------------------------
with tab4:
    st.subheader("⚙️ Medallion Architecture Monitoring & Metadata")
    
    col_h1, col_h2, col_h3 = st.columns(3)
    
    with col_h1:
        st.markdown("### Raw Scraper Coverage")
        # Split source list to see which portals are pulling the weights
        source_list = []
        for src_list in df_listings["sources"]:
            source_list.extend(src_list)
        if source_list:
            source_counts = pd.Series(source_list).value_counts().reset_index()
            source_counts.columns = ["Scraper Portal", "Record Count"]
            
            fig_pie = px.pie(
                source_counts, 
                values="Record Count", 
                names="Scraper Portal", 
                color="Scraper Portal",
                color_discrete_map={"property24": "#3B82F6", "privateproperty": "#10B981"}
            )
            st.plotly_chart(fig_pie, use_container_width=True)
            
    with col_h2:
        st.markdown("### Deduplication Overlap")
        dup_count = len(df_listings[df_listings["sources"].apply(len) > 1])
        unique_total = len(df_listings)
        overlap_pct = (dup_count / unique_total) * 100 if unique_total > 0 else 0
        
        st.metric(
            label="Overlap Listings", 
            value=f"{dup_count} Properties", 
            help="Properties that were extracted from BOTH Property24 and Private Property and successfully merged into a single Silver layer row."
        )
        st.write(f"This indicates that **{overlap_pct:.1f}%** of the listings aggregated were cross-listed on both South African real estate platforms.")
        st.info("The pipeline uses Geodesic matching within 25 meters, checking bedroom matches and matching price ranges to detect identical property offerings.")
        
    with col_h3:
        st.markdown("### Suburb Staleness (Market Stagnation)")
        # Check staleness ratio across suburbs
        if not df_trends.empty:
            fig_stale = px.bar(
                df_trends.sort_values("stale_ratio"),
                x="stale_ratio",
                y="suburb",
                orientation="h",
                title="Stale Listings Ratio (Listed 60+ Days)",
                labels={"stale_ratio": "Stale Listings Ratio", "suburb": "Suburb"},
                color="stale_ratio",
                color_continuous_scale="YlOrRd"
            )
            fig_stale.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_stale, use_container_width=True)
            
    # Display config settings
    st.markdown("---")
    st.subheader("🔧 System Configurations")
    st.json({
        "Database File Path": config.DB_PATH,
        "Medallion Bronze Directory": config.BRONZE_DIR,
        "Medallion Silver Directory": config.SILVER_DIR,
        "Medallion Gold Directory": config.GOLD_DIR,
        "Deduplication Distance Max (Meters)": config.DEDUPLICATION_MAX_DISTANCE_METERS,
        "Deduplication Price Variance Limit (%)": f"{config.DEDUPLICATION_PRICE_DIFF_PERCENT * 100}%",
        "Market Staleness Threshold (Days)": config.STALE_LISTINGS_DAYS,
        "Pipeline Mode (USE_MOCK_DATA)": config.USE_MOCK_DATA
    })
