import os
import duckdb
import pandas as pd
import config
from src.database.connection import get_db_connection
from orchestrator import run_pipeline

def test_end_to_end_pipeline():
    print("=" * 60)
    print("RUNNING END-TO-END PIPELINE VALIDATION TEST")
    print("=" * 60)
    
    # 1. Force run pipeline in mock mode
    print("[Test] Executing pipeline in Mock Mode...")
    run_pipeline(force_mock=True)
    
    # 2. Verify files are created
    silver_parquet_path = os.path.join(config.SILVER_DIR, "listings_clean.parquet")
    print(f"[Test] Checking Silver Parquet file: {silver_parquet_path}")
    assert os.path.exists(silver_parquet_path), "Silver Parquet file does not exist!"
    
    df_silver = pd.read_parquet(silver_parquet_path)
    print(f"[Test] Silver Parquet contains {len(df_silver)} cleaned, deduplicated rows.")
    assert len(df_silver) > 0, "Silver Parquet is empty!"
    
    # 3. Connect to Gold DuckDB and run validation queries
    print(f"[Test] Querying Gold DuckDB: {config.DB_PATH}")
    assert os.path.exists(config.DB_PATH), "Gold DuckDB database file does not exist!"
    
    conn = get_db_connection()
    try:
        # Check listings table
        listings_count = conn.execute("SELECT COUNT(*) FROM gold_listings").fetchone()[0]
        print(f"[Test] gold_listings count: {listings_count}")
        assert listings_count > 0, "gold_listings table is empty!"
        
        # Check that price is always positive and float
        null_prices = conn.execute("SELECT COUNT(*) FROM gold_listings WHERE price IS NULL OR price <= 0").fetchone()[0]
        assert null_prices == 0, f"Found {null_prices} listings with invalid prices!"
        
        # Check duplicates merged count
        merged_count = conn.execute("SELECT COUNT(*) FROM gold_listings WHERE len(sources) > 1").fetchone()[0]
        print(f"[Test] Number of listings with merged duplicates (both sources): {merged_count}")
        assert merged_count > 0, "No duplicate listings were merged! Check deduplication logic."
        
        # Check undervalued count
        undervalued_count = conn.execute("SELECT COUNT(*) FROM gold_listings WHERE is_undervalued = TRUE").fetchone()[0]
        print(f"[Test] Number of undervalued listings found: {undervalued_count}")
        
        # Check stale count
        stale_count = conn.execute("SELECT COUNT(*) FROM gold_listings WHERE is_stale = TRUE").fetchone()[0]
        print(f"[Test] Number of stale listings found: {stale_count}")
        
        # Check suburb trends table
        trends_count = conn.execute("SELECT COUNT(*) FROM gold_suburb_trends").fetchone()[0]
        print(f"[Test] gold_suburb_trends count: {trends_count}")
        assert trends_count > 0, "gold_suburb_trends table is empty!"
        
        # Check school correlation table
        school_corr_count = conn.execute("SELECT COUNT(*) FROM gold_school_correlation").fetchone()[0]
        print(f"[Test] gold_school_correlation count: {school_corr_count}")
        assert school_corr_count > 0, "gold_school_correlation table is empty!"
        
        print("\n" + "=" * 60)
        print("SUCCESS: ALL PIPELINE VERIFICATIONS PASSED!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n[Test] Validation failed with error: {e}")
        raise e
    finally:
        conn.close()

if __name__ == "__main__":
    test_end_to_end_pipeline()
