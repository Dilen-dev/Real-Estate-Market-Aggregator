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
# We map the exact subregion URL paths used by Property24 and Private Property
TARGET_SUBURBS = {
    "Gauteng": [
        {
            "name": "Sandton", 
            "city": "Johannesburg", 
            "lat": -26.1076, 
            "lon": 28.0567,
            "p24_path": "/for-sale/sandton/gauteng/432",
            "pp_path": "/for-sale/gauteng/johannesburg/sandton/176"
        },
        {
            "name": "Randburg", 
            "city": "Johannesburg", 
            "lat": -26.0936, 
            "lon": 27.9733,
            "p24_path": "/for-sale/randburg/gauteng/418",
            "pp_path": "/for-sale/gauteng/johannesburg/randburg/177"
        },
        {
            "name": "Rosebank", 
            "city": "Johannesburg", 
            "lat": -26.1458, 
            "lon": 28.0431,
            "p24_path": "/for-sale/rosebank/johannesburg/gauteng/2676",
            "pp_path": "/for-sale/gauteng/johannesburg/rosebank/286"
        },
        {
            "name": "Midrand", 
            "city": "Johannesburg", 
            "lat": -25.9983, 
            "lon": 28.1252,
            "p24_path": "/for-sale/midrand/gauteng/283",
            "pp_path": "/for-sale/gauteng/johannesburg/midrand/178"
        }
    ],
    "Western Cape": [
        {
            "name": "Cape Town CBD", 
            "city": "Cape Town", 
            "lat": -33.9249, 
            "lon": 18.4241,
            "p24_path": "/for-sale/cape-town-city-centre/cape-town/western-cape/11693",
            "pp_path": "/for-sale/western-cape/cape-town/cape-town-city-bowl/65"
        },
        {
            "name": "Sea Point", 
            "city": "Cape Town", 
            "lat": -33.9189, 
            "lon": 18.3888,
            "p24_path": "/for-sale/sea-point/cape-town/western-cape/11718",
            "pp_path": "/for-sale/western-cape/cape-town/atlantic-seaboard/sea-point/296"
        },
        {
            "name": "Green Point", 
            "city": "Cape Town", 
            "lat": -33.9056, 
            "lon": 18.4047,
            "p24_path": "/for-sale/green-point/cape-town/western-cape/11716",
            "pp_path": "/for-sale/western-cape/cape-town/atlantic-seaboard/green-point/292"
        },
        {
            "name": "Rondebosch", 
            "city": "Cape Town", 
            "lat": -33.9678, 
            "lon": 18.4739,
            "p24_path": "/for-sale/rondebosch/cape-town/western-cape/11762",
            "pp_path": "/for-sale/western-cape/cape-town/southern-suburbs/rondebosch/278"
        }
    ]
}

# Deduplication Thresholds
DEDUPLICATION_MAX_DISTANCE_METERS = 25.0  # Max distance between properties to consider them duplicates
DEDUPLICATION_PRICE_DIFF_PERCENT = 0.05    # Max price difference (5%) to confirm it is the same listing

# Analytics config
STALE_LISTINGS_DAYS = 60  # Days on market to classify a listing as "stale"
