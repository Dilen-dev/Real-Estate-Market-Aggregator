import os
import glob
import json
import re
import math
import pandas as pd
import config

def clean_property24_listing(listing, suburb_name):
    """Normalizes Property24 data fields into standard formats."""
    try:
        # Price extraction (e.g. "R 2 450 000" or "R 2,450,000")
        price_raw = listing.get("price_raw")
        if not price_raw or "POA" in price_raw:
            return None
        price_numeric = re.sub(r"[^\d]", "", price_raw)
        price = float(price_numeric) if price_numeric else None
        
        # Beds and Baths
        beds, baths = 0, 0
        features = listing.get("features", [])
        for feat in features:
            feat_lower = feat.lower()
            if "bedroom" in feat_lower or "bed" in feat_lower:
                match = re.search(r"(\d+(\.\d+)?)", feat)
                if match:
                    beds = int(float(match.group(1)))
            elif "bathroom" in feat_lower or "bath" in feat_lower:
                match = re.search(r"(\d+(\.\d+)?)", feat)
                if match:
                    # e.g., 2.5 bathrooms, we keep as float
                    baths = float(match.group(1))
                    
        # Size extraction (e.g., "Floor Size 120 m²" or "Erf Size 450 m²")
        size_m2 = None
        for feat in features:
            feat_lower = feat.lower()
            if "size" in feat_lower and ("m²" in feat_lower or "sq" in feat_lower):
                match = re.search(r"(\d+(\.\d+)?)", feat)
                if match:
                    size_m2 = float(match.group(1))
                    
        # Days listed (e.g. "12 days ago", "Today")
        days_on_market = 0
        days_listed_text = listing.get("days_listed", "0").lower()
        if "day" in days_listed_text:
            match = re.search(r"(\d+)", days_listed_text)
            if match:
                days_on_market = int(match.group(1))
                
        # School details
        school_info = listing.get("school_info", {})
        school_rating = school_info.get("rating", 5)
        school_distance = school_info.get("distance_km", 2.0)
        
        return {
            "source_id": listing.get("id"),
            "source_site": "property24",
            "title": listing.get("title", f"{beds} Bed Property"),
            "price": price,
            "address": listing.get("address_raw", "").strip(),
            "suburb": suburb_name,
            "beds": beds,
            "baths": baths,
            "size_m2": size_m2,
            "latitude": float(listing.get("latitude")),
            "longitude": float(listing.get("longitude")),
            "days_on_market": days_on_market,
            "school_rating": school_rating,
            "school_distance_km": school_distance
        }
    except Exception as e:
        # If parsing fails, we skip this row
        return None

def clean_private_property_listing(listing, suburb_name):
    """Normalizes Private Property data fields into standard formats."""
    try:
        # Price extraction (e.g. "R 2 450 000" or "R2450k")
        price_raw = listing.get("asking_price")
        if not price_raw or "POA" in price_raw:
            return None
            
        price_raw = price_raw.lower().replace(" ", "")
        if 'k' in price_raw:
            # handle R2450k format
            match = re.search(r"r(\d+)", price_raw)
            price = float(match.group(1)) * 1000 if match else None
        else:
            price_numeric = re.sub(r"[^\d]", "", price_raw)
            price = float(price_numeric) if price_numeric else None
            
        # Beds and Baths
        beds = 0
        beds_raw = listing.get("bed_count")
        if beds_raw:
            match = re.search(r"(\d+)", beds_raw)
            beds = int(match.group(1)) if match else 0
            
        baths = 0.0
        baths_raw = listing.get("bath_count")
        if baths_raw:
            match = re.search(r"(\d+(\.\d+)?)", baths_raw)
            baths = float(match.group(1)) if match else 0.0
            
        # Size extraction (e.g. "120 sqm" or "120 m²")
        size_m2 = None
        size_raw = listing.get("floor_area")
        if size_raw:
            match = re.search(r"(\d+(\.\d+)?)", size_raw)
            size_m2 = float(match.group(1)) if match else None
            
        # Days on market (e.g., "15 days", "New")
        days_on_market = 0
        time_raw = listing.get("time_on_market", "").lower()
        if "day" in time_raw:
            match = re.search(r"(\d+)", time_raw)
            days_on_market = int(match.group(1)) if match else 0
            
        # School details
        school_rating = listing.get("school_rating_index", 5)
        school_dist_raw = listing.get("school_dist", "2.0 km")
        school_distance = 2.0
        match = re.search(r"(\d+(\.\d+)?)", school_dist_raw)
        if match:
            school_distance = float(match.group(1))
            
        geo = listing.get("geo", {})
        
        return {
            "source_id": listing.get("listing_id"),
            "source_site": "privateproperty",
            "title": listing.get("heading", f"{beds} Bed Property"),
            "price": price,
            "address": listing.get("location_name", "").strip(),
            "suburb": suburb_name,
            "beds": beds,
            "baths": baths,
            "size_m2": size_m2,
            "latitude": float(geo.get("lat")),
            "longitude": float(geo.get("lon")),
            "days_on_market": days_on_market,
            "school_rating": school_rating,
            "school_distance_km": school_distance
        }
    except Exception as e:
        return None

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculates geodesic distance in meters between two coordinates."""
    R = 6371000.0  # Earth radius in meters
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def run_deduplication(df):
    """Deduplicates listings based on distance, price range, and layout features."""
    if df.empty:
        return df
        
    listings = df.to_dict('records')
    deduplicated = []
    
    # Track statistics
    duplicates_merged = 0
    
    for item in listings:
        is_duplicate = False
        
        # Check against already added listings
        for existing in deduplicated:
            # 1. Geo proximity check
            dist = haversine_distance(
                item["latitude"], item["longitude"], 
                existing["latitude"], existing["longitude"]
            )
            
            if dist <= config.DEDUPLICATION_MAX_DISTANCE_METERS:
                # 2. Check layout (beds must match)
                if item["beds"] == existing["beds"]:
                    # 3. Check price similarity (within threshold percentage)
                    price_diff = abs(item["price"] - existing["price"]) / max(item["price"], existing["price"])
                    
                    if price_diff <= config.DEDUPLICATION_PRICE_DIFF_PERCENT:
                        # Found duplicate! Merge them.
                        is_duplicate = True
                        duplicates_merged += 1
                        
                        # Add source details
                        if item["source_site"] not in existing["sources"]:
                            existing["sources"].append(item["source_site"])
                            existing["original_ids"].append(item["source_id"])
                        
                        # Average out quantitative fields to reduce scraping jitter
                        existing["price"] = round((existing["price"] + item["price"]) / 2, 2)
                        if item["size_m2"] and existing["size_m2"]:
                            existing["size_m2"] = round((existing["size_m2"] + item["size_m2"]) / 2, 2)
                        elif item["size_m2"]:
                            existing["size_m2"] = item["size_m2"]
                            
                        # Keep the lower days on market (fresher listing age)
                        existing["days_on_market"] = min(existing["days_on_market"], item["days_on_market"])
                        break
                        
        if not is_duplicate:
            # Convert to a format ready for multi-source tracking
            new_item = item.copy()
            new_item["sources"] = [item["source_site"]]
            new_item["original_ids"] = [item["source_id"]]
            
            # Clean up base source variables since they are merged now
            del new_item["source_site"]
            del new_item["source_id"]
            
            deduplicated.append(new_item)
            
    print(f"[Deduplication] Merged {duplicates_merged} duplicate listings.")
    return pd.DataFrame(deduplicated)

def run_silver_pipeline():
    """Runs the Bronze-to-Silver ETL pipeline."""
    print("Running Bronze to Silver layer pipeline...")
    
    # 1. Find all bronze json files
    bronze_files = glob.glob(os.path.join(config.BRONZE_DIR, "*.json"))
    if not bronze_files:
        print("[Silver Pipeline] No raw listings found in Bronze directory. Run scrapers first.")
        return
        
    all_cleaned = []
    quarantine_count = 0
    raw_total = 0
    
    for filepath in bronze_files:
        with open(filepath, "r", encoding="utf-8") as f:
            file_data = json.load(f)
            
        source = file_data.get("source")
        suburb = file_data.get("suburb")
        listings = file_data.get("data", [])
        
        raw_total += len(listings)
        
        for listing in listings:
            cleaned_row = None
            if source == "property24":
                cleaned_row = clean_property24_listing(listing, suburb)
            elif source == "privateproperty":
                cleaned_row = clean_private_property_listing(listing, suburb)
                
            # Schema Validation & Quarantine Check
            if cleaned_row:
                # Essential fields check
                if cleaned_row["price"] is None or cleaned_row["latitude"] is None or cleaned_row["longitude"] is None:
                    quarantine_count += 1
                else:
                    all_cleaned.append(cleaned_row)
            else:
                quarantine_count += 1
                
    print(f"[Silver Pipeline] Loaded {raw_total} raw records. Validated: {len(all_cleaned)}, Quarantined: {quarantine_count}")
    
    df_cleaned = pd.DataFrame(all_cleaned)
    
    # 2. Deduplicate
    df_deduplicated = run_deduplication(df_cleaned)
    
    # 3. Save as parquet
    silver_output_path = os.path.join(config.SILVER_DIR, "listings_clean.parquet")
    df_deduplicated.to_parquet(silver_output_path, index=False)
    
    print(f"[Silver Pipeline] Saved {len(df_deduplicated)} deduplicated, cleaned listings to {silver_output_path}")

if __name__ == "__main__":
    run_silver_pipeline()
