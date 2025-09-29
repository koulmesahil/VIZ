from playwright.sync_api import sync_playwright
import pandas as pd
import json
from datetime import datetime
import time

def get_exhibition_details(browser, url, museum_name):
    """Visit an exhibition page and extract description"""
    try:
        print(f"      Fetching details from: {url[:60]}...")
        # Create a new page instead of reusing the existing one
        detail_page = browser.new_page()
        detail_page.goto(url, wait_until="networkidle", timeout=30000)
        time.sleep(2)
        
        description = ""
        
        # Try different description selectors based on museum
        if "metmuseum.org" in url:
            selectors = [
                "div.exhibition__description p",
                "div[class*='description'] p",
                "div[class*='intro'] p",
                ".rich-text p",
                "article p"
            ]
        elif "guggenheim.org" in url:
            selectors = [
                "div.exhibition-description p",
                "div[class*='description'] p",
                "div.content p",
                "article p"
            ]
        else:
            selectors = [
                "div[class*='description'] p",
                "div[class*='intro'] p",
                "article p",
                "main p"
            ]
        
        # Try each selector
        for selector in selectors:
            elems = detail_page.query_selector_all(selector)
            if elems:
                # Get first few paragraphs
                paragraphs = []
                for elem in elems[:3]:  # Get up to 3 paragraphs
                    text = elem.inner_text().strip()
                    if len(text) > 20:  # Must be substantial
                        paragraphs.append(text)
                
                if paragraphs:
                    description = " ".join(paragraphs)
                    break
        
        # If no description found, try getting any substantial text
        if not description:
            all_paragraphs = detail_page.query_selector_all("p")
            for p in all_paragraphs[:5]:
                text = p.inner_text().strip()
                if len(text) > 50 and not any(skip in text.lower() for skip in ['cookie', 'privacy', 'search', 'menu']):
                    description = text
                    break
        
        detail_page.close()  # Close the detail page
        return description[:500]  # Limit to 500 chars
        
    except Exception as e:
        print(f"      Error getting details: {e}")
        return ""

def scrape_met(fetch_descriptions=True):
    """Scrape The Met exhibitions"""
    print("\nScraping The Met...")
    exhibitions = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto("https://www.metmuseum.org/exhibitions", wait_until="networkidle", timeout=60000)
            time.sleep(3)
            
            selectors_to_try = [
                "article.met-card",
                "div.exhibition-card",
                ".card--exhibition",
                "article[class*='card']",
                "div[class*='exhibition']"
            ]
            
            cards = []
            for selector in selectors_to_try:
                cards = page.query_selector_all(selector)
                if cards:
                    print(f"  Found {len(cards)} exhibitions using selector: {selector}")
                    break
            
            for idx, card in enumerate(cards):
                try:
                    # Get title
                    title = ""
                    for t_sel in ["h3", "h2", ".card__title", "[class*='title']"]:
                        elem = card.query_selector(t_sel)
                        if elem:
                            title = elem.inner_text().strip()
                            break
                    
                    # Get date
                    date = ""
                    for d_sel in [".card__date", "[class*='date']", "time"]:
                        elem = card.query_selector(d_sel)
                        if elem:
                            date = elem.inner_text().strip()
                            break
                    
                    # Get URL
                    url = ""
                    link = card.query_selector("a")
                    if link:
                        url = link.get_attribute("href") or ""
                        if url and not url.startswith("http"):
                            url = f"https://www.metmuseum.org{url}"
                    
                    # Get description from card if available
                    description = ""
                    desc_elem = card.query_selector("p, div[class*='description']")
                    if desc_elem:
                        description = desc_elem.inner_text().strip()
                    
                    if title:
                        print(f"    ✓ {title[:50]}")
                        
                        # Fetch full description if URL exists and fetch_descriptions is True
                        if fetch_descriptions and url and url.startswith("http"):
                            full_desc = get_exhibition_details(browser, url, "The Met")
                            if full_desc:
                                description = full_desc
                        
                        exhibitions.append({
                            "museum": "The Met",
                            "title": title,
                            "date": date,
                            "description": description,
                            "url": url,
                            "timestamp": datetime.now().isoformat()
                        })
                        
                except Exception as e:
                    print(f"    Error parsing card: {e}")
                    continue
                    
        except Exception as e:
            print(f"  Error loading page: {e}")
        finally:
            browser.close()
    
    return exhibitions

def scrape_guggenheim(fetch_descriptions=True):
    """Scrape Guggenheim exhibitions"""
    print("\nScraping Guggenheim...")
    exhibitions = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            page.goto("https://www.guggenheim.org/exhibitions", wait_until="networkidle", timeout=60000)
            time.sleep(3)
            
            selectors_to_try = [
                "article",
                "div[class*='exhibition']",
                "[class*='card']",
                "div.item"
            ]
            
            cards = []
            for selector in selectors_to_try:
                cards = page.query_selector_all(selector)
                if cards:
                    print(f"  Found {len(cards)} exhibitions using selector: {selector}")
                    break
            
            for card in cards:
                try:
                    # Get title
                    title = ""
                    for t_sel in ["h2", "h3", "h4", "[class*='title']"]:
                        elem = card.query_selector(t_sel)
                        if elem:
                            title = elem.inner_text().strip()
                            break
                    
                    # Get date
                    date = ""
                    for d_sel in ["[class*='date']", "time", "span"]:
                        elem = card.query_selector(d_sel)
                        if elem and elem.inner_text():
                            text = elem.inner_text().strip()
                            if any(month in text.lower() for month in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']):
                                date = text
                                break
                    
                    # Get URL
                    url = ""
                    link = card.query_selector("a")
                    if link:
                        url = link.get_attribute("href") or ""
                        if url and not url.startswith("http"):
                            url = f"https://www.guggenheim.org{url}"
                    
                    # Get description from card
                    description = ""
                    desc_elem = card.query_selector("p, div[class*='description']")
                    if desc_elem:
                        description = desc_elem.inner_text().strip()
                    
                    if title:
                        print(f"    ✓ {title[:50]}")
                        
                        # Fetch full description
                        if fetch_descriptions and url and url.startswith("http"):
                            full_desc = get_exhibition_details(browser, url, "Guggenheim")
                            if full_desc:
                                description = full_desc
                        
                        exhibitions.append({
                            "museum": "Guggenheim",
                            "title": title,
                            "date": date,
                            "description": description,
                            "url": url,
                            "timestamp": datetime.now().isoformat()
                        })
                        
                except Exception as e:
                    print(f"    Error parsing card: {e}")
                    continue
                    
        except Exception as e:
            print(f"  Error loading page: {e}")
        finally:
            browser.close()
    
    return exhibitions

def main():
    print("Starting NYC Museums Exhibition Scraper...")
    print("=" * 60)
    
    # Ask user if they want to fetch descriptions (slower)
    fetch_desc = input("\nFetch full descriptions? (slower, visits each page) [y/n]: ").lower().strip() == 'y'
    
    all_exhibitions = []
    
    # Scrape each museum
    scrapers = [
        lambda: scrape_met(fetch_desc),
        lambda: scrape_guggenheim(fetch_desc)
    ]
    
    for scraper in scrapers:
        try:
            exhibitions = scraper()
            all_exhibitions.extend(exhibitions)
            time.sleep(2)  # Be polite between requests
        except Exception as e:
            print(f"Failed to scrape museum: {e}")
            continue
    
    # Save results
    if all_exhibitions:
        df = pd.DataFrame(all_exhibitions)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        csv_filename = f"nyc_museums_exhibitions_{timestamp}.csv"
        json_filename = f"nyc_museums_exhibitions_{timestamp}.json"
        
        df.to_csv(csv_filename, index=False, encoding='utf-8')
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(all_exhibitions, f, indent=2, ensure_ascii=False)
        
        print("\n" + "=" * 60)
        print(f"✓ Successfully scraped {len(df)} exhibitions")
        print(f"✓ Saved to {csv_filename}")
        print(f"✓ Saved to {json_filename}")
        print("\nSummary by museum:")
        print(df['museum'].value_counts().to_string())
        
        # Show sample with descriptions
        if fetch_desc:
            print("\n" + "=" * 60)
            print("Sample exhibitions with descriptions:")
            print("=" * 60)
            for idx, row in df.head(3).iterrows():
                print(f"\n{row['museum']}: {row['title']}")
                print(f"Date: {row['date']}")
                print(f"Description: {row['description'][:150]}...")
                print(f"URL: {row['url']}")
    else:
        print("\n⚠ No exhibitions were scraped. Check the selectors.")

if __name__ == "__main__":
    main()