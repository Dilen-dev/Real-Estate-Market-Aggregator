import os
import pandas as pd
import duckdb
import config
from src.database.connection import get_db_connection, initialize_database

def run_gold_pipeline():
    """Aggregates silver clean data and loads analytical tables in Gold layer (DuckDB)."""
    print("Running Silver to Gold layer analytics pipeline...")
    
    # Check if silver parquet exists
    silver_parquet_path = os.path.join(config.SILVER_DIR, "listings_clean.parquet")
    if not os.path.exists(silver_parquet_path):
        print(f"[Gold Pipeline] Silver parquet file not found at {silver_parquet_path}. Run Silver pipeline first.")
        return
        
    # Ensure tables are initialized
    initialize_database()
    
    # Connect to DuckDB
    conn = get_db_connection()
    
    try:
        # Load parquet file into a temporary view
        conn.execute(f"CREATE OR REPLACE TEMPORARY VIEW raw_silver AS SELECT * FROM read_parquet('{silver_parquet_path}')")
        
        # Check rows in view
        res = conn.execute("SELECT COUNT(*) FROM raw_silver").fetchone()
        print(f"[Gold Pipeline] Loaded {res[0]} listings from Silver Parquet view.")
        
        # 1. Compute Base metrics with Price per m2 and stale listings flags
        # Also compute suburb average price per m2 by bedroom count
        # and calculate valuation index: (listing_price_per_m2 / suburb_avg_price_per_m2_for_same_bed_count)
        print("[Gold Pipeline] Computing price metrics, stale properties, and neighborhood valuations...")
        
        # Create temp table with suburb bedroom averages
        conn.execute("""
            CREATE OR REPLACE TEMPORARY TABLE suburb_bed_averages AS
            SELECT 
                suburb, 
                beds, 
                AVG(price / NULLIF(size_m2, 0)) as avg_price_per_m2_suburb_beds
            FROM raw_silver
            WHERE size_m2 IS NOT NULL AND size_m2 > 0
            GROUP BY suburb, beds
        """)
        
        # Overwrite gold_listings with metrics joined
        conn.execute("DELETE FROM gold_listings")
        conn.execute(f"""
            INSERT INTO gold_listings (
                id, title, price, address, suburb, beds, baths, size_m2, 
                latitude, longitude, days_on_market, school_rating, school_distance_km, 
                sources, original_ids, price_per_m2, is_stale, valuation_index, is_undervalued
            )
            SELECT 
                -- Generate a hash-based unique string if ID is missing or represent as combined sources
                MD5(s.address || s.price::VARCHAR || s.beds::VARCHAR) as id,
                s.title,
                s.price,
                s.address,
                s.suburb,
                s.beds,
                s.baths,
                s.size_m2,
                s.latitude,
                s.longitude,
                s.days_on_market,
                s.school_rating,
                s.school_distance_km,
                s.sources,
                s.original_ids,
                -- Price per square meter
                CASE WHEN s.size_m2 > 0 THEN ROUND(s.price / s.size_m2, 2) ELSE NULL END as price_per_m2,
                -- Stale listing calculation
                CASE WHEN s.days_on_market >= {config.STALE_LISTINGS_DAYS} THEN TRUE ELSE FALSE END as is_stale,
                -- Valuation Index (lower means cheaper than suburb average for same beds)
                CASE 
                    WHEN s.size_m2 > 0 AND a.avg_price_per_m2_suburb_beds > 0 
                    THEN ROUND((s.price / s.size_m2) / a.avg_price_per_m2_suburb_beds, 4) 
                    ELSE NULL 
                END as valuation_index,
                -- Undervalued flag: priced 15% or more below neighborhood beds average
                CASE 
                    WHEN s.size_m2 > 0 AND a.avg_price_per_m2_suburb_beds > 0 AND ((s.price / s.size_m2) / a.avg_price_per_m2_suburb_beds) <= 0.85
                    THEN TRUE 
                    ELSE FALSE 
                END as is_undervalued
            FROM raw_silver s
            LEFT JOIN suburb_bed_averages a 
                ON s.suburb = a.suburb 
                AND s.beds = a.beds
        """)
        
        # 2. Aggregate Suburb Trends
        print("[Gold Pipeline] Aggregating suburb levels market trends...")
        conn.execute("DELETE FROM gold_suburb_trends")
        conn.execute(f"""
            INSERT INTO gold_suburb_trends (
                suburb, total_listings, avg_price, avg_size_m2, 
                avg_price_per_m2, avg_days_on_market, stale_listings_count, 
                stale_ratio, avg_school_rating
            )
            SELECT 
                suburb,
                COUNT(*) as total_listings,
                ROUND(AVG(price), 2) as avg_price,
                ROUND(AVG(size_m2), 2) as avg_size_m2,
                ROUND(AVG(price_per_m2), 2) as avg_price_per_m2,
                ROUND(AVG(days_on_market), 1) as avg_days_on_market,
                SUM(CASE WHEN is_stale THEN 1 ELSE 0 END) as stale_listings_count,
                ROUND(SUM(CASE WHEN is_stale THEN 1.0 ELSE 0.0 END) / COUNT(*), 4) as stale_ratio,
                ROUND(AVG(school_rating), 1) as avg_school_rating
            FROM gold_listings
            GROUP BY suburb
        """)
        
        # 3. Compute school rating correlation
        print("[Gold Pipeline] Computing correlation between local school ratings and property prices...")
        conn.execute("DELETE FROM gold_school_correlation")
        conn.execute("""
            INSERT INTO gold_school_correlation (
                school_rating_bucket, avg_price, avg_price_per_m2, total_listings
            )
            SELECT 
                CASE 
                    WHEN school_rating >= 8 THEN '8-10 High'
                    WHEN school_rating >= 4 THEN '4-7 Medium'
                    ELSE '1-3 Low'
                END as school_rating_bucket,
                ROUND(AVG(price), 2) as avg_price,
                ROUND(AVG(price_per_m2), 2) as avg_price_per_m2,
                COUNT(*) as total_listings
            FROM gold_listings
            WHERE price_per_m2 IS NOT NULL
            GROUP BY 1
            ORDER BY school_rating_bucket DESC
        """)
        
        # Log counts to verify success
        listings_count = conn.execute("SELECT COUNT(*) FROM gold_listings").fetchone()[0]
        undervalued_count = conn.execute("SELECT COUNT(*) FROM gold_listings WHERE is_undervalued = TRUE").fetchone()[0]
        trends_count = conn.execute("SELECT COUNT(*) FROM gold_suburb_trends").fetchone()[0]
        
        print(f"[Gold Pipeline] Analytical Gold storage updated successfully:")
        print(f"  - Total listings parsed: {listings_count}")
        print(f"  - Undervalued listings detected: {undervalued_count}")
        print(f"  - Suburbs profiled: {trends_count}")
        
    except Exception as e:
        print(f"[Gold Pipeline] Failed to complete Gold analytical ETL: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    run_gold_pipeline()
