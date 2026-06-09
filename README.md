# South African Real Estate Market Aggregator

## Overview
This project is an end-to-end data engineering and analytics pipeline designed to scrape, clean, aggregate, and visualize real estate listings from top South African property portals (Property24 and Private Property). The goal is to uncover market inefficiencies, highlight undervalued properties, and provide comprehensive ROI and market trend analysis.

## Architecture & Technology Stack
The system is built on a **Medallion Data Architecture** (Bronze, Silver, Gold layers) and relies on the following key technologies:
- **Language**: Python 3.8+
- **Data Processing**: Pandas, PyArrow
- **Database / Data Warehouse**: DuckDB (Lightweight, embedded analytical database)
- **Web Scraping**: Playwright, BeautifulSoup4
- **Dashboard / UI**: Streamlit, Plotly (for interactive mapping and charts)
- **Geocoding**: Geopy

## Medallion Architecture Breakdown

### 1. Ingestion Layer (Bronze)
Located in `src/scrapers/`, this layer is responsible for raw data extraction.
- **Target Sources**: Playwright/BeautifulSoup pipelines for Property24 (`property24.py`) and Private Property (`private_property.py`).
- **Target Regions**: Pre-configured for prominent South African suburbs across Gauteng (Sandton, Randburg, Rosebank, Midrand) and Western Cape (Cape Town CBD, Sea Point, Green Point, Rondebosch).
- **Mock Data Engine**: Includes a robust `mock_generator.py` module to generate synthetically realistic listings. This is highly useful for pipeline testing and downstream dashboard UI refinement without hitting IP limits or managing HTTP overhead (controlled via `USE_MOCK_DATA` in `config.py`).
- **Output**: Raw, unvalidated JSON extracts stored in the `data/bronze/` directory.

### 2. Processing Layer (Silver)
Located in `src/pipeline/bronze_to_silver.py`.
- **Purpose**: Normalizing heterogeneous data schemas from disparate portal sources, filling missing values, standardizing dates, and executing core deduplication.
- **Intelligent Deduplication**: Because physical properties are frequently cross-listed on multiple portals by different estate agents, the pipeline employs physical spatial proximity matching (within a 25-meter geodesic radius) paired with asking-price variance constraints (within 5%) to merge overlapping cross-platform records into a single, reliable source-of-truth row.

### 3. Analytics Layer (Gold)
Located in `src/pipeline/silver_to_gold.py`.
- **Purpose**: Creating enriched, aggregated tables ready for Business Intelligence (BI) consumption and persisting them in an embedded DuckDB database (`data/gold/real_estate.db`).
- **Key Metrics Generated**:
  - `valuation_index`: Programmatically flags properties listing below the standard price per square meter for their respective bedroom size and local suburb. Properties assessed at an index < 0.85 are surfaced as prospective bargain deals (representing a 15%+ discount compared to localized averages).
  - `is_stale`: Indicates properties lingering on the market (listed 60+ days), which might offer higher negotiation leverage.
  - Aggregated datasets mapping school proximities alongside suburb-level average pricing charts.

### 4. Presentation & Dashboarding
Located at `src/dashboard/app.py`.
A fully-featured modern Streamlit web application providing data-driven insights through 4 main views:
1. **Map & Property Search**: An interactive Plotly Mapbox scatter visualization. Properties are scaled by total price and color-coded by algorithmic assessment (Undervalued vs Normal vs Stale) with full tooltip interactivity.
2. **Investment Deals & ROI Calculator**: Spotlights the highest-arbitrage flagged properties and features a dynamic property investor calculator customized specifically for South African market realities—factoring in real-time calculated SARS Transfer Duty brackets and fluctuating prime lending rates to estimate projected Gross Rental Yield and Monthly Net Cashflow.
3. **Market Insights & Schools**: Breaks down asking price-per-square-meter valuations across contrasting suburbs and displays layout configurations (Bedroom vs Price boxes) to help assess development trends.
4. **Data Pipeline Health**: Allows transparency and monitoring over internal system telemetry, including overlapping property deduplication logs, raw scraper contribution source charts, and tracking suburb stagnation (staleness ratios).

## Setup & Running the Pipeline

Ensure you have Python installed, clone the repository, and proceed with the following steps.

```bash
# 1. Install required dependencies
pip install -r requirements.txt

# 2. Run the end-to-end pipeline (orchestrator handles scraping and ETL execution)
# You can force the use of mock data or live scraping by appending flags
python orchestrator.py --mock
# or
python orchestrator.py --scrape

# 3. Launch the Streamlit analytical dashboard
streamlit run src/dashboard/app.py
```

## System Configuration
Central system constants, directory structures, geospatial deduplication thresholds, staleness limits, and target provincial URLs are maintained within `config.py` for easily extending the aggregator's reach to new provinces or property portals.

--- 
*This project focuses on demonstrating data engineering capabilities encompassing web scraping orchestration, geographical deduplication algorithms, DuckDB integration, and practical business-aligned BI visualization.*
