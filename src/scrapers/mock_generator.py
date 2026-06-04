import os
import json
import random
from datetime import datetime, timedelta
import config

# Standard property types in South Africa
PROPERTY_TYPES = ["House", "Townhouse", "Apartment", "Penthouse", "Cluster House"]

# Street names for mock addresses
STREET_NAMES = [
    "Main Road", "Rivonia Road", "West Street", "Grayston Drive", "Beach Road", 
    "Main Road", "Liesbeek Parkway", "Campground Road", "Somerset Road", 
    "Helen Joseph Street", "William Nicol Drive", "Jan Smuts Avenue"
]

def generate_mock_data():
    """Generates mock raw JSON files for Property24 and Private Property in bronze folder."""
    print("Starting mock data generation for South African real estate...")
    
    # We will generate a base list of "true" properties first, then scrape them on both portals
    # to simulate duplicates and portal-specific listings.
    
    for province, suburbs in config.TARGET_SUBURBS.items():
        for suburb in suburbs:
            suburb_name = suburb["name"]
            suburb_lat = suburb["lat"]
            suburb_lon = suburb["lon"]
            
            # Base price multiplier for the suburb
            # Sea Point, Sandton, Rosebank are expensive. Randburg, Midrand are moderate.
            if suburb_name in ["Sea Point", "Sandton", "Rosebank", "Green Point"]:
                price_multiplier = 25000  # R/m2 average
            elif suburb_name in ["Cape Town CBD", "Rondebosch"]:
                price_multiplier = 18000
            else:
                price_multiplier = 12000
                
            true_listings = []
            
            # Generate 15-25 true listings per suburb
            num_listings = random.randint(15, 25)
            for i in range(num_listings):
                prop_type = random.choice(PROPERTY_TYPES)
                
                # Sizes (m2) based on property type
                if prop_type == "Apartment":
                    size_m2 = random.randint(45, 120)
                    beds = random.randint(1, 3)
                    baths = random.randint(1, 2)
                elif prop_type in ["Townhouse", "Cluster House"]:
                    size_m2 = random.randint(100, 220)
                    beds = random.randint(2, 4)
                    baths = random.randint(2, 3)
                elif prop_type == "Penthouse":
                    size_m2 = random.randint(180, 400)
                    beds = random.randint(3, 5)
                    baths = random.randint(3, 4)
                else:  # House
                    size_m2 = random.randint(150, 600)
                    beds = random.randint(3, 6)
                    baths = random.randint(2, 5)
                    
                # Calculate price with some noise
                base_price = size_m2 * price_multiplier
                price = int(base_price * random.uniform(0.8, 1.4))
                
                # Limit price to realistic bounds (e.g. rounded to nearest R10k or R50k)
                price = (price // 10000) * 10000
                
                # Proximity to school simulation (1 = low, 10 = high rating)
                # Suburbs like Rondebosch (many top schools) and Sandton have high school ratings
                if suburb_name in ["Rondebosch", "Sandton"]:
                    school_rating = random.randint(8, 10)
                else:
                    school_rating = random.randint(4, 9)
                
                # Proximity in km to nearest school (0.1km to 5km)
                school_distance = round(random.uniform(0.2, 4.5), 1)
                
                # Days on market: some fresh, some stale (60+ days)
                days_on_market = random.choice([
                    random.randint(1, 15),   # Fresh
                    random.randint(16, 59),  # Medium
                    random.randint(60, 150)  # Stale
                ])
                
                # Coordinates slightly offset from suburb center
                lat = suburb_lat + random.uniform(-0.012, 0.012)
                lon = suburb_lon + random.uniform(-0.012, 0.012)
                
                street_num = random.randint(1, 250)
                street_name = random.choice(STREET_NAMES)
                address = f"{street_num} {street_name}, {suburb_name}, {suburb['city']}"
                
                # Create a true listing object
                true_listings.append({
                    "id": f"prop_{suburb_name.lower().replace(' ', '_')}_{i:03d}",
                    "address": address,
                    "street_number": street_num,
                    "street_name": street_name,
                    "price": price,
                    "beds": beds,
                    "baths": baths,
                    "size_m2": size_m2,
                    "prop_type": prop_type,
                    "lat": lat,
                    "lon": lon,
                    "days_on_market": days_on_market,
                    "school_rating": school_rating,
                    "school_distance_km": school_distance
                })
                
            # Split listings: 
            # - 40% will be listed on BOTH sites (duplicates to test deduplication)
            # - 30% only on Property24
            # - 30% only on Private Property
            
            p24_data = []
            pp_data = []
            
            for listing in true_listings:
                prob = random.random()
                
                # Create a Zillow-like (Property24) representation
                p24_entry = {
                    "id": f"p24-{random.randint(100000000, 999999999)}",
                    "title": f"{listing['beds']} Bed {listing['prop_type']} in {suburb_name}",
                    "price_raw": f"R {listing['price']:,}".replace(",", " "),  # e.g., "R 2 450 000"
                    "address_raw": listing['address'],
                    "features": [
                        f"{listing['beds']} Bedrooms",
                        f"{listing['baths']} Bathrooms",
                        f"Floor Size {listing['size_m2']} m²" if random.choice([True, False]) else f"Erf Size {listing['size_m2'] + 100} m²"
                    ],
                    "days_listed": f"{listing['days_on_market']} days ago" if listing['days_on_market'] > 1 else "Today",
                    "latitude": listing['lat'],
                    "longitude": listing['lon'],
                    "school_info": {
                        "rating": listing['school_rating'],
                        "distance_km": listing['school_distance_km']
                    }
                }
                
                # Create a Realtor-like (Private Property) representation
                # Slightly different format
                size_label = random.choice(["sqm", "m²", "Square Meters"])
                pp_entry = {
                    "listing_id": f"PP-{random.randint(100000, 999999)}",
                    "heading": f"Stunning {listing['beds']} BR {listing['prop_type']} - {suburb_name}",
                    "asking_price": f"R{listing['price'] // 1000}k" if random.random() < 0.15 else f"R {listing['price']}",  # e.g. "R2450k" or "R 2450000"
                    "location_name": f"{listing['street_number']} {listing['street_name']}, {suburb_name}",  # missing city
                    "bed_count": f"{listing['beds']} Beds",
                    "bath_count": f"{listing['baths']} Bath",
                    "floor_area": f"{listing['size_m2']} {size_label}",
                    "time_on_market": f"{listing['days_on_market']} days" if listing['days_on_market'] > 0 else "New",
                    "geo": {
                        "lat": listing['lat'] + random.uniform(-0.00005, 0.00005),  # micro GPS jitter
                        "lon": listing['lon'] + random.uniform(-0.00005, 0.00005)
                    },
                    "school_rating_index": listing['school_rating'],
                    "school_dist": f"{listing['school_distance_km']} km"
                }
                
                if prob < 0.40:
                    # BOTH (Duplicate)
                    p24_data.append(p24_entry)
                    pp_data.append(pp_entry)
                elif prob < 0.70:
                    # Only Property24
                    p24_data.append(p24_entry)
                else:
                    # Only Private Property
                    pp_data.append(pp_entry)
            
            # Save files to Bronze directory
            save_json_file("property24", suburb_name, p24_data)
            save_json_file("privateproperty", suburb_name, pp_data)

    print("Mock data generation completed successfully.")

def save_json_file(site_name, suburb_name, data):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_suburb = suburb_name.lower().replace(" ", "_")
    filename = f"{site_name}_{safe_suburb}_{timestamp}.json"
    filepath = os.path.join(config.BRONZE_DIR, filename)
    
    record = {
        "source": site_name,
        "suburb": suburb_name,
        "scraped_at": datetime.now().isoformat(),
        "listings_count": len(data),
        "data": data
    }
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=4, ensure_ascii=False)
        
    print(f"[Mock Generator] Saved {len(data)} listings to {filepath}")

if __name__ == "__main__":
    generate_mock_data()
