import os
import argparse
import config
from src.scrapers.mock_generator import generate_mock_data
from src.scrapers.property24 import Property24Scraper
from src.scrapers.private_property import PrivatePropertyScraper
from src.pipeline.bronze_to_silver import run_silver_pipeline
from src.pipeline.silver_to_gold import run_gold_pipeline

def run_pipeline(force_mock=False, force_scrape=False):
    """Orchestrates the real estate medallion data pipeline."""
    print("=" * 60)
    print("SOUTH AFRICAN REAL ESTATE MARKET AGGREGATOR PIPELINE")
    print("=" * 60)
    
    # 1. Ingestion Phase (Bronze)
    use_mock = config.USE_MOCK_DATA
    if force_mock:
        use_mock = True
    elif force_scrape:
        use_mock = False
        
    print(f"[Orchestration] Phase 1: Ingestion Mode = {'MOCK DATA' if use_mock else 'LIVE SCRAPING'}")
    config.USE_MOCK_DATA = use_mock
    
    if use_mock:
        # Clear existing bronze folder to avoid stacking old mock files
        # (This simulates a clean daily scrape trigger)
        import glob
        old_files = glob.glob(os.path.join(config.BRONZE_DIR, "*.json"))
        for f in old_files:
            try:
                os.remove(f)
            except Exception:
                pass
        
        generate_mock_data()
    else:
        # Run live scrapers using Playwright
        p24 = Property24Scraper()
        pp = PrivatePropertyScraper()
        
        for province, suburbs in config.TARGET_SUBURBS.items():
            for suburb in suburbs:
                # Scrape Property24
                p24_listings = p24.scrape_suburb(suburb)
                p24.save_to_bronze(p24_listings, suburb["name"])
                
                # Scrape Private Property
                pp_listings = pp.scrape_suburb(suburb)
                pp.save_to_bronze(pp_listings, suburb["name"])
                
    print("-" * 60)
    # 2. Cleaning & Transformation (Silver)
    print("[Orchestration] Phase 2: Processing Silver Layer (Normalizing & Deduplicating)...")
    run_silver_pipeline()
    
    print("-" * 60)
    # 3. Analytics & Modeling (Gold)
    print("[Orchestration] Phase 3: Processing Gold Layer (Database & Metrics)...")
    run_gold_pipeline()
    
    print("=" * 60)
    print("PIPELINE EXECUTION COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Real Estate Aggregator pipeline.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--mock", action="store_true", help="Force ingestion of simulated mock data")
    group.add_argument("--scrape", action="store_true", help="Force running Playwright live scrapers")
    
    args = parser.parse_args()
    
    run_pipeline(force_mock=args.mock, force_scrape=args.scrape)
