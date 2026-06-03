import os
import time
import csv
from bs4 import BeautifulSoup
from openai import OpenAI
from playwright.sync_api import sync_playwright

api_key = os.getenv('api_key')

# === CONFIG ===
ACRA_CSV = r"C:\Users\CaelenChin\Downloads\EntitiesRegisteredwithACRA.csv"
MAX_SEARCH_RESULTS = 3
OUT_DIR = "cached_pages"
os.makedirs(OUT_DIR, exist_ok=True)

# === SETUP OPENAI CLIENT ===
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# === Load ACRA records ===
def load_acra_csv(file_path):
    records = []
    with open(file_path, newline='', encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            records.append({
                "uen": row["uen"],
                "entity_name": row["entity_name"],
            })
    return records

# === Generate Search Query ===
def generate_search_query(company_name):
    prompt = f"""
Generate a concise search query (just the query string, no explanation) to find public information about the leadership or key decision makers of the following Singapore-based company:

Company: {company_name}

Output only the query, e.g.:
"CompanyName founder CEO site:linkedin.com OR site:techinasia.com"
"""
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You generate web search queries."},
            {"role": "user", "content": prompt}
        ]
    )
    query = response.choices[0].message.content.strip()
    return query.strip('"')

# === DuckDuckGo Search ===
def search_duckduckgo(query, max_results=3):
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://duckduckgo.com/")
        page.fill('input[name="q"]', query)
        page.keyboard.press("Enter")
        page.wait_for_timeout(4000)

        result_links = page.locator('[data-testid="result-title-a"]').all()
        for link in result_links[:max_results]:
            title = link.inner_text().strip()
            href = link.get_attribute("href")
            if href and href.startswith("http"):
                results.append({"title": title, "link": href})
        browser.close()

    return results

# === Scrape and Save HTML ===
def scrape_and_save_html(url, save_path):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            print(f"Opening URL: {url}")
            page.goto(url, timeout=15000)
            page.wait_for_timeout(3000)
            html = page.content()
            if len(html) < 1000:
                print("⚠️ Page content seems too short.")
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"✅ HTML saved to: {save_path}")
            browser.close()
            return True
    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        return False

# === Main logic ===
def run_batch_scraping(records, batch_size=1):
    for i, record in enumerate(records[:batch_size]):
        print(f"\n🔍 [{i+1}] {record['entity_name']}")
        query = generate_search_query(record["entity_name"])
        print(f"Query: {query}")

        results = search_duckduckgo(query, MAX_SEARCH_RESULTS)
        print("Search Results:", results)
        for j, result in enumerate(results):
            filename = f"{record['entity_name'].replace(' ', '_')}_{j}.html"
            filepath = os.path.join(OUT_DIR, filename)
            if os.path.exists(filepath):
                print(f"⏩ Already scraped: {filepath}")
                continue
            print(f"🌐 Scraping: {result['link']}")
            success = scrape_and_save_html(result["link"], filepath)
            if success:
                print(f"✅ Saved: {filepath}")
            time.sleep(2)

# === Run ===
if __name__ == "__main__":
    acra_records = load_acra_csv(ACRA_CSV)
    run_batch_scraping(acra_records, batch_size=10)  # change batch_size as needed
