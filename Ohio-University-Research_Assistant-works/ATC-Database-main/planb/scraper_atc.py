import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import sys
import os

# Configuration
BASE_URL = "https://atcddd.fhi.no/atc_ddd_index/"
# Determine output path relative to this script's location
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_FILE = os.path.join(SCRIPT_DIR, "atc_hierarchy_scraped.csv")

# Global storage
all_codes = {} # code -> name

def get_soup(url):
    """Fetches a URL and returns a BeautifulSoup object."""
    try:
        time.sleep(0.5) # Polite delay
        response = requests.get(url)
        response.raise_for_status()
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

def scrape_recursive(url, level):
    """Recursively scrapes ATC codes and names."""
    soup = get_soup(url)
    if not soup:
        return

    print(f"Scraping Level {level}: {url}")

    # Logic for L5 (Table)
    # L5 pages usually have a table with specific headers
    # But sometimes L4 pages also list L5s.
    # The structure seems to be:
    # L1 -> List of links
    # L2 -> List of links
    # L3 -> List of links
    # L4 -> List of links (to L5) OR Table of L5s?
    
    # Let's look at the sample code's logic:
    # L1, L2, L3, L4 are scraped by looking for links in a paragraph.
    # L5 is scraped from a table.
    
    # We will try to find both links and tables on every page to be robust.
    
    # 1. Find links in the content area (for L1-L4)
    # The sample uses: #content > div:nth-child(5) > div:nth-child(2) > p (for L1)
    # And #last_updated previous sibling (for others)
    
    # A more generic approach: Look for <b><a href="...">...</a></b> pattern which seems common for categories.
    # Or just all links with ?code=
    
    content_div = soup.select_one("#content")
    if not content_div:
        return

    # Extract codes from links (Categories)
    # Pattern: <b><a href="./?code=...">Name</a></b> or similar
    # The sample regex was: ([\w\d]+)\s+\<b\>\<a\s?href\=\"\.(\/\?.+?)\">([\w\s\.\\\/\,\-\(\)]+)\<\/a\>
    # This implies the code is text BEFORE the bold link?
    # Example: "A <b><a href="...">ALIMENTARY TRACT...</a></b>"
    
    # Let's iterate over 'p' tags and look for this structure
    paragraphs = content_div.find_all('p')
    
    found_sublevels = False
    
    for p in paragraphs:
        # Check if this paragraph contains ATC links
        if "code=" in str(p):
            # Iterate through children to parse "Code Link" pattern
            # This is tricky with BS4 if the code is a text node before the tag.
            # Let's use the text content and some simple parsing or regex
            
            # Regex is probably safest given the sample used it
            import re
            # Modified regex to be more flexible with spaces and quotes
            # Looking for: Code (whitespace) <b><a href="./?code=...">Name</a></b>
            # Note: The href might be "./?code=A" or "/atc_ddd_index/?code=A"
            link_pattern = re.compile(r"([A-Z0-9]+)\s+<b><a\s+href=\"([^\"]+)\">([^<]+)</a></b>")
            
            matches = link_pattern.findall(str(p))
            for code, href, name in matches:
                code = code.strip()
                name = name.strip()
                
                # Store in global dict
                if code not in all_codes:
                    all_codes[code] = name
                    # print(f"Found: {code} - {name}")
                
                # Recurse if length < 7 (L5 is 7 chars)
                # Actually, L4 is 5 chars. If we are at L4, the links might be to L5?
                # Or L5s are in a table.
                # Let's assume if we found a link, it's a category (L1-L4).
                
                # Construct absolute URL
                if href.startswith('.'):
                    next_url = BASE_URL + href[2:]
                elif href.startswith('/'):
                    # href might be /atc_ddd_index/?code=...
                    # BASE_URL is https://atcddd.fhi.no/atc_ddd_index/
                    # We need to handle this carefully.
                    if href.startswith('/atc_ddd_index/'):
                         next_url = "https://atcddd.fhi.no" + href
                    else:
                         next_url = "https://atcddd.fhi.no" + href
                else:
                    next_url = BASE_URL + href
                
                # Fix ampersands
                next_url = next_url.replace('&amp;', '&')
                
                # Recurse
                # To avoid infinite loops or re-scraping, we could check depth or code length
                # L1 (1 char) -> L2 (3 chars) -> L3 (4 chars) -> L4 (5 chars)
                if len(code) < 5:
                    found_sublevels = True
                    scrape_recursive(next_url, level + 1)
                elif len(code) == 5:
                    # We are at L4, next is L5.
                    # L5s might be in a table on the NEXT page.
                    scrape_recursive(next_url, level + 1)

    # 2. Find L5s in Table (Leaf nodes)
    # Selector: #content > ul > table
    table = content_div.select_one("table")
    if table:
        rows = table.find_all("tr")
        # Skip header
        for row in rows[1:]:
            cols = row.find_all("td")
            if len(cols) >= 2:
                # Col 0: ATC code (might be empty if repeating)
                # Col 1: Name
                code_text = cols[0].get_text(strip=True)
                name_text = cols[1].get_text(strip=True)
                
                # Handle empty code (continuation) - though for hierarchy we usually need the code
                # If code is empty, it shares the code with previous? No, usually different DDDs for same code.
                # But we only care about Code-Name mapping.
                if code_text:
                    # Only care if it's a 7-char code (L5)
                    if len(code_text) == 7:
                        if code_text not in all_codes:
                            all_codes[code_text] = name_text
                            # print(f"Found L5: {code_text} - {name_text}")

def process_data():
    print(f"Total unique codes found: {len(all_codes)}")
    
    # Convert to DataFrame
    df_data = [{'atc_code': k, 'atc_name': v} for k, v in all_codes.items()]
    df = pd.DataFrame(df_data)
    
    # Filter for Level 5 (7 chars)
    l5_df = df[df['atc_code'].str.len() == 7].copy()
    print(f"Level 5 codes found: {len(l5_df)}")
    
    if l5_df.empty:
        print("No Level 5 codes found. Exiting.")
        return

    # Helper to get name
    def get_name(code):
        return all_codes.get(code, "Unknown")

    # Reconstruct Hierarchy
    l5_df['ATC_Code'] = l5_df['atc_code']
    l5_df['ATC_Name'] = l5_df['atc_name']
    
    l5_df['ATC_L4_Code'] = l5_df['ATC_Code'].str[:5]
    l5_df['ATC_L4_Name'] = l5_df['ATC_L4_Code'].apply(get_name)
    
    l5_df['ATC_L3_Code'] = l5_df['ATC_Code'].str[:4]
    l5_df['ATC_L3_Name'] = l5_df['ATC_L3_Code'].apply(get_name)
    
    l5_df['ATC_L2_Code'] = l5_df['ATC_Code'].str[:3]
    l5_df['ATC_L2_Name'] = l5_df['ATC_L2_Code'].apply(get_name)
    
    l5_df['ATC_L1_Code'] = l5_df['ATC_Code'].str[:1]
    l5_df['ATC_L1_Name'] = l5_df['ATC_L1_Code'].apply(get_name)

    # Select columns
    output_columns = [
        'ATC_Code', 'ATC_Name',
        'ATC_L4_Code', 'ATC_L4_Name',
        'ATC_L3_Code', 'ATC_L3_Name',
        'ATC_L2_Code', 'ATC_L2_Name',
        'ATC_L1_Code', 'ATC_L1_Name'
    ]
    
    final_df = l5_df[output_columns]
    
    # Save
    final_df.to_csv(OUTPUT_FILE, index=False)
    print(f"Saved to {OUTPUT_FILE}")

def main():
    print("Starting scraper...")
    # Start at Root
    scrape_recursive(BASE_URL, 1)
    
    print("Scraping complete. Processing data...")
    process_data()

if __name__ == "__main__":
    main()
