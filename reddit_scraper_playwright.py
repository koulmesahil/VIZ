from playwright.sync_api import sync_playwright
import pandas as pd
import json
from datetime import datetime
import time

class MetExhibitionScraper:
    def __init__(self):
        self.exhibitions_data = []

    def scrape_exhibitions(self):
        with sync_playwright() as p:
            print("Launching browser...")
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            url = "https://www.metmuseum.org/exhibitions"
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            time.sleep(5)  # Wait longer for dynamic content

            # Scroll to bottom to trigger dynamic loading
            for i in range(5):
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                time.sleep(2)

            # Try main selector and alternative selectors
            cards = page.query_selector_all('div.card--exhibition')
            print(f"Found {len(cards)} exhibition cards with 'div.card--exhibition'")
            if not cards:
                # Try alternative selector for exhibition links
                print("No exhibition cards found. Trying alternative selector for exhibition links...")
                links = page.query_selector_all('a[href*="/exhibitions/"]')
                print(f"Found {len(links)} links with '/exhibitions/' in href")
                for link in links:
                    try:
                        title = link.inner_text().strip()
                        url = link.get_attribute('href')
                        full_url = f"https://www.metmuseum.org{url}" if url and url.startswith('/') else url
                        if title and url:
                            self.exhibitions_data.append({'title': title, 'date': '', 'description': '', 'url': full_url, 'timestamp': datetime.now().isoformat()})
                            print(f"  ✓ Alt scraped: {title[:50]}...")
                    except Exception as e:
                        print(f"  Error extracting alt exhibition: {e}")
                        continue
            else:
                for card in cards:
                    try:
                        title_elem = card.query_selector('h3.card__title')
                        title = title_elem.inner_text().strip() if title_elem else ""
                        date_elem = card.query_selector('div.card__date')
                        date = date_elem.inner_text().strip() if date_elem else ""
                        desc_elem = card.query_selector('div.card__description')
                        description = desc_elem.inner_text().strip() if desc_elem else ""
                        link_elem = card.query_selector('a.card__link')
                        url = link_elem.get_attribute('href') if link_elem else ""
                        full_url = f"https://www.metmuseum.org{url}" if url and url.startswith('/') else url
                        timestamp = datetime.now().isoformat()
                        exhibition_data = {
                            'title': title,
                            'date': date,
                            'description': description,
                            'url': full_url,
                            'timestamp': timestamp
                        }
                        self.exhibitions_data.append(exhibition_data)
                        print(f"  ✓ Scraped: {title[:50]}...")
                    except Exception as e:
                        print(f"  Error extracting exhibition: {e}")
                        continue
            browser.close()
            print("\n✓ Browser closed")

    def scrape_exhibition_details(self):
        """Visit each exhibition URL and extract a detailed description."""
        with sync_playwright() as p:
            print("\nScraping detailed descriptions for each exhibition...")
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={'width': 1920, 'height': 1080})
            page = context.new_page()
            for ex in self.exhibitions_data:
                url = ex.get('url', '')
                if not url:
                    continue
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    time.sleep(2)
                    # Try to extract main description (Met uses .exhibition-detail__intro or .exhibition-detail__description)
                    desc_elem = page.query_selector('.exhibition-detail__intro, .exhibition-detail__description, .exhibition-detail__body')
                    description = desc_elem.inner_text().strip() if desc_elem else ""
                    ex['description'] = description
                    print(f"  ✓ Description scraped for: {ex.get('title', '')[:50]}...")
                except Exception as e:
                    print(f"  Error scraping description for {ex.get('title', '')[:50]}: {e}")
                    continue
            browser.close()
            print("\n✓ Finished scraping descriptions.")

    def save_data(self, output_format='both', filename_prefix='met_exhibitions'):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        exhibitions_df = pd.DataFrame(self.exhibitions_data)
        if output_format in ['csv', 'both']:
            exhibitions_csv = f"{filename_prefix}_{timestamp}.csv"
            exhibitions_df.to_csv(exhibitions_csv, index=False, encoding='utf-8')
            print(f"\n✓ Saved exhibitions to: {exhibitions_csv}")
        if output_format in ['json', 'both']:
            exhibitions_json = f"{filename_prefix}_{timestamp}.json"
            with open(exhibitions_json, 'w', encoding='utf-8') as f:
                json.dump(self.exhibitions_data, f, indent=2, ensure_ascii=False)
            print(f"✓ Saved exhibitions to: {exhibitions_json}")
        return exhibitions_df

    def generate_summary_report(self):
        if not self.exhibitions_data:
            print("\nNo data collected yet.")
            return
        print(f"\n{'='*60}")
        print("SUMMARY REPORT")
        print(f"{'='*60}")
        print(f"\nTotal exhibitions collected: {len(self.exhibitions_data)}")
        # Count by year (if date contains year)
        years = []
        for ex in self.exhibitions_data:
            if ex['date']:
                year = ex['date'][-4:] if ex['date'][-4:].isdigit() else None
                if year:
                    years.append(year)
        if years:
            year_counts = pd.Series(years).value_counts()
            print(f"\n{'Year':<10} {'Exhibitions':<10}")
            print("-" * 25)
            for year, count in year_counts.items():
                print(f"{year:<10} {count:<10}")

# ========================================
# USAGE EXAMPLE
# ========================================

if __name__ == "__main__":
    # STEP 1: Install required packages
    # pip install playwright pandas
    # playwright install chromium
    
    # STEP 2: Initialize scraper
    scraper = MetExhibitionScraper()
    
    # STEP 3: Scrape exhibitions
    scraper.scrape_exhibitions()
    
    # STEP 4: Scrape detailed descriptions
    scraper.scrape_exhibition_details()
    
    # STEP 5: Generate summary
    scraper.generate_summary_report()
    
    # STEP 6: Save data
    exhibitions_df = scraper.save_data(output_format='both', filename_prefix='met_exhibitions')
    
    print("\n✓ Scraping complete!")