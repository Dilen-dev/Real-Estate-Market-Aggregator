import os
import time
from bs4 import BeautifulSoup
from src.scrapers.base_scraper import BaseScraper
import config

class PrivatePropertyScraper(BaseScraper):
    def __init__(self):
        super().__init__("privateproperty")
        
    def scrape_suburb(self, suburb_info):
        """Scrapes Private Property for sale listings in a specific suburb."""
        suburb_name = suburb_info["name"]
        city = suburb_info["city"]
        
        print(f"[PrivateProperty] Beginning scrape for {suburb_name}, {city}...")
        
        if config.USE_MOCK_DATA:
            print(f"[PrivateProperty] Mock Mode enabled. Skipping network request for {suburb_name}.")
            return []
            
        # Target specific route mapped in config
        url = f"https://www.privateproperty.co.za{suburb_info['pp_path']}"
        
        listings = []
        
        try:
            from playwright.sync_api import sync_playwright
            
            with sync_playwright() as p:
                print(f"[PrivateProperty] Launching headless browser to scrape: {url}")
                browser = p.chromium.launch(
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled"]
                )
                
                context = browser.new_context(
                    user_agent=self.get_random_user_agent(),
                    viewport={"width": 1280, "height": 800},
                    locale="en-ZA",
                    timezone_id="Africa/Johannesburg"
                )
                
                page = context.new_page()
                page.set_default_timeout(30000)
                
                # Navigate
                response = page.goto(url)
                print(f"[PrivateProperty] Mapped URL: {url}")
                print(f"[PrivateProperty] Status code: {response.status}, Page Title: '{page.title()}'")
                
                if response.status != 200:
                    print(f"[PrivateProperty] Received status code {response.status} from portal. Cloudflare blocking suspected.")
                    browser.close()
                    return []
                    
                # Wait for listings cards container
                page.wait_for_selector(".results-list", timeout=5000)
                
                content = page.content()
                soup = BeautifulSoup(content, 'html.parser')
                
                # Private Property property cards: e.g. class '.listing-card' or '.listingResult'
                cards = soup.select(".listing-result, .listing-card")
                
                for card in cards:
                    try:
                        price_elem = card.select_one(".price, .asking-price")
                        price = price_elem.text.strip() if price_elem else None
                        
                        heading_elem = card.select_one(".title, .heading")
                        heading = heading_elem.text.strip() if heading_elem else None
                        
                        address_elem = card.select_one(".address, .location")
                        address = address_elem.text.strip() if address_elem else None
                        
                        # Beds and Baths
                        beds_elem = card.select_one(".beds, .bedroom-count")
                        beds = beds_elem.text.strip() if beds_elem else None
                        
                        baths_elem = card.select_one(".baths, .bathroom-count")
                        baths = baths_elem.text.strip() if baths_elem else None
                        
                        size_elem = card.select_one(".size, .floor-area")
                        size = size_elem.text.strip() if size_elem else None
                        
                        listing_id = card.get('id') or f"pp-{hash(address or price)}"
                        
                        if price and address:
                            listings.append({
                                "listing_id": listing_id,
                                "heading": heading,
                                "asking_price": price,
                                "location_name": address,
                                "bed_count": beds,
                                "bath_count": baths,
                                "floor_area": size,
                                "time_on_market": "Unknown",
                                "geo": {
                                    "lat": suburb_info["lat"],
                                    "lon": suburb_info["lon"]
                                }
                            })
                    except Exception as e:
                        print(f"[PrivateProperty] Error parsing individual listing card: {e}")
                        continue
                        
                browser.close()
                
        except ImportError:
            print("[PrivateProperty] Playwright not installed. Please run pip install playwright.")
        except Exception as e:
            print(f"[PrivateProperty] Scraping failed due to error: {e}")
            print("[PrivateProperty] WARNING: Cloudflare anti-bot may have blocked the request.")
            print("[PrivateProperty] Recommended: Set config.USE_MOCK_DATA = True to verify your pipeline.")
            
        return listings
