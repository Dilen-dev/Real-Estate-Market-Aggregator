import os
import time
from bs4 import BeautifulSoup
from src.scrapers.base_scraper import BaseScraper
import config

class Property24Scraper(BaseScraper):
    def __init__(self):
        super().__init__("property24")
        
    def scrape_suburb(self, suburb_info):
        """Scrapes Property24 for sale listings in a specific suburb."""
        suburb_name = suburb_info["name"]
        city = suburb_info["city"]
        
        print(f"[Property24] Beginning scrape for {suburb_name}, {city}...")
        
        if config.USE_MOCK_DATA:
            print(f"[Property24] Mock Mode enabled. Skipping network request for {suburb_name}.")
            return []
            
        # Target specific route mapped in config
        url = f"https://www.property24.com{suburb_info['p24_path']}"
        
        listings = []
        
        # We wrap in a try-except because playwright might not be installed or browser might fail
        try:
            from playwright.sync_api import sync_playwright
            
            with sync_playwright() as p:
                print(f"[Property24] Launching headless browser to scrape: {url}")
                # Launch browser with stealth-like parameters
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
                # Set timeout to 30 seconds
                page.set_default_timeout(30000)
                
                # Navigate to the page
                response = page.goto(url)
                print(f"[Property24] Mapped URL: {url}")
                print(f"[Property24] Status code: {response.status}, Page Title: '{page.title()}'")
                
                if response.status != 200:
                    print(f"[Property24] Received status code {response.status} from portal. Cloudflare block suspected.")
                    browser.close()
                    return []
                    
                # Wait for listing elements to load
                page.wait_for_selector(".p24_results", timeout=5000)
                
                # Get page source
                content = page.content()
                soup = BeautifulSoup(content, 'html.parser')
                
                # Extract property cards
                # Property24 cards usually have class like '.p24_propertyCard'
                cards = soup.select(".p24_propertyCard")
                
                for card in cards:
                    try:
                        # Extract price (e.g. "R 1 500 000")
                        price_elem = card.select_one(".p24_price")
                        price = price_elem.text.strip() if price_elem else None
                        
                        # Extract title (e.g. "3 Bed House")
                        title_elem = card.select_one(".p24_title")
                        title = title_elem.text.strip() if title_elem else None
                        
                        # Extract location/address
                        address_elem = card.select_one(".p24_address")
                        address = address_elem.text.strip() if address_elem else None
                        
                        # Extract features (beds, baths, size)
                        features = []
                        feature_spans = card.select(".p24_featureDetails span")
                        for span in feature_spans:
                            if span.get('title'):
                                features.append(f"{span.text.strip()} {span.get('title')}")
                            else:
                                features.append(span.text.strip())
                                
                        listing_id = card.get('data-property-id') or f"p24-{hash(address or price)}"
                        
                        if price and address:
                            listings.append({
                                "id": listing_id,
                                "title": title,
                                "price_raw": price,
                                "address_raw": address,
                                "features": features,
                                "days_listed": "Unknown",  # Site-dependent extraction
                                "latitude": suburb_info["lat"],  # Fallback to suburb coordinates
                                "longitude": suburb_info["lon"]
                            })
                    except Exception as e:
                        print(f"[Property24] Error parsing individual property card: {e}")
                        continue
                
                browser.close()
                
        except ImportError:
            print("[Property24] Playwright not installed. Please run pip install playwright.")
        except Exception as e:
            print(f"[Property24] Scraping failed due to error: {e}")
            print("[Property24] WARNING: Cloudflare anti-bot may have blocked the request.")
            print("[Property24] Recommended: Set config.USE_MOCK_DATA = True to verify your pipeline.")
            
        return listings
