import os
import json
import random
from datetime import datetime
from abc import ABC, abstractmethod
import config

class BaseScraper(ABC):
    def __init__(self, name):
        self.name = name
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/115.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
        ]

    def get_random_user_agent(self):
        return random.choice(self.user_agents)

    @abstractmethod
    def scrape_suburb(self, suburb_info):
        """Scrapes property listings for a specific suburb and returns a list of dictionaries."""
        pass

    def save_to_bronze(self, data, suburb_name):
        """Saves scraped data into the Bronze raw layer as a JSON file."""
        if not data:
            print(f"[{self.name}] No data collected for {suburb_name}. Skipping save.")
            return None
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_suburb_name = suburb_name.lower().replace(" ", "_")
        filename = f"{self.name}_{safe_suburb_name}_{timestamp}.json"
        filepath = os.path.join(config.BRONZE_DIR, filename)
        
        # Prepare the metadata wrapper
        bronze_record = {
            "source": self.name,
            "suburb": suburb_name,
            "scraped_at": datetime.now().isoformat(),
            "listings_count": len(data),
            "data": data
        }
        
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(bronze_record, f, indent=4, ensure_ascii=False)
            
        print(f"[{self.name}] Saved {len(data)} raw listings for {suburb_name} to {filepath}")
        return filepath
