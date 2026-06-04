import os
import duckdb
import config

def get_db_connection():
    """Returns a DuckDB connection object connected to our Gold database."""
    # Ensure gold directory exists
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    return duckdb.connect(config.DB_PATH)

def initialize_database():
    """Initializes the database schema for the Gold layer analytical tables."""
    print(f"[Database] Initializing DuckDB database at {config.DB_PATH}...")
    conn = get_db_connection()
    
    try:
        # Create gold_listings table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gold_listings (
                id VARCHAR PRIMARY KEY,
                title VARCHAR,
                price DOUBLE,
                address VARCHAR,
                suburb VARCHAR,
                beds INTEGER,
                baths DOUBLE,
                size_m2 DOUBLE,
                latitude DOUBLE,
                longitude DOUBLE,
                days_on_market INTEGER,
                school_rating INTEGER,
                school_distance_km DOUBLE,
                sources VARCHAR[],
                original_ids VARCHAR[],
                price_per_m2 DOUBLE,
                is_stale BOOLEAN,
                valuation_index DOUBLE, -- price_per_m2 / suburb_avg_price_per_m2_same_beds
                is_undervalued BOOLEAN
            )
        """)
        
        # Create gold_suburb_trends table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gold_suburb_trends (
                suburb VARCHAR PRIMARY KEY,
                total_listings INTEGER,
                avg_price DOUBLE,
                avg_size_m2 DOUBLE,
                avg_price_per_m2 DOUBLE,
                avg_days_on_market DOUBLE,
                stale_listings_count INTEGER,
                stale_ratio DOUBLE,
                avg_school_rating DOUBLE
            )
        """)
        
        # Create gold_school_correlation table
        conn.execute("""
            CREATE TABLE IF NOT EXISTS gold_school_correlation (
                school_rating_bucket VARCHAR,
                avg_price DOUBLE,
                avg_price_per_m2 DOUBLE,
                total_listings INTEGER
            )
        """)
        
        print("[Database] Database tables initialized successfully.")
    except Exception as e:
        print(f"[Database] Failed to initialize database: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    initialize_database()
