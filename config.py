import os

# Base directory of the project
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Data directory path
DATA_DIR = os.path.join(BASE_DIR, "data")
BRONZE_DIR = os.path.join(DATA_DIR, "bronze")
SILVER_DIR = os.path.join(DATA_DIR, "silver")
GOLD_DIR = os.path.join(DATA_DIR, "gold")

# Ensure directories exist
for directory in [BRONZE_DIR, SILVER_DIR, GOLD_DIR]:
    os.makedirs(directory, exist_ok=True)

# Database path (DuckDB file)
DB_PATH = os.path.join(GOLD_DIR, "real_estate.db")

# Development/Pipeline settings
USE_MOCK_DATA = True  # Toggle True to use mock generators, False to run Playwright scrapers

# Target suburbs & regions for scraping and mock generation
# We focus on a mix of Gauteng (GP) and Western Cape (WC)
TARGET_SUBURBS = {
    "Gauteng": [
        {"name": "Sandton", "city": "Johannesburg", "lat": -26.1076, "lon": 28.0567},
        {"name": "Randburg", "city": "Johannesburg", "lat": -26.0936, "lon": 27.9733},
        {"name": "Rosebank", "city": "Johannesburg", "lat": -26.1458, "lon": 28.0431},
        {"name": "Midrand", "city": "Johannesburg", "lat": -25.9983, "lon": 28.1252},
    ],
    "Western Cape": [
        {"name": "Cape Town CBD", "city": "Cape Town", "lat": -33.9249, "lon": 18.4241},
        {"name": "Sea Point", "city": "Cape Town", "lat": -33.9189, "lon": 18.3888},
        {"name": "Green Point", "city": "Cape Town", "lat": -33.9056, "lon": 18.4047},
        {"name": "Rondebosch", "city": "Cape Town", "lat": -33.9678, "lon": 18.4739},
    ]
}

# Deduplication Thresholds
DEDUPLICATION_MAX_DISTANCE_METERS = 25.0  # Max distance between properties to consider them duplicates
DEDUPLICATION_PRICE_DIFF_PERCENT = 0.05    # Max price difference (5%) to confirm it is the same listing

# Analytics config
STALE_LISTINGS_DAYS = 60  # Days on market to classify a listing as "stale"
