import os
import csv
import time
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
from urllib.parse import quote_plus
from playwright.sync_api import sync_playwright

api_key = os.getenv('api_key')
# === CONFIG ===
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
ACRA_CSV = r"C:\Users\CaelenChin\Downloads\EntitiesRegisteredwithACRA.csv"
MAX_SEARCH_RESULTS = 10

# === Load ACRA company data ===
def load_acra_csv(file_path):
    records = []
    with open(file_path, newline='', encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            records.append({
                "uen": row["uen"],
                "entity_name": row["entity_name"],
                "entity_type": row["entity_type_desc"],
                "issue_date": row["uen_issue_date"],
                "address": row["reg_street_name"],
                "postal": row["reg_postal_code"]
            })
    return records

from sklearn.preprocessing import normalize

def semantic_search(query, top_k=5):
    import faiss, json
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("BAAI/bge-small-en")
    query_embedding = model.encode([query])
    query_embedding = normalize(query_embedding)

    index = faiss.read_index("company_docs.index")

    with open("meta.json", "r", encoding="utf-8") as f:
        metas = json.load(f)
    with open("docs.json", "r", encoding="utf-8") as f:
        docs = json.load(f)

    D, I = index.search(query_embedding, top_k)
    results = [{"text": docs[i], "meta": metas[i]} for i in I[0]]
    return results

# === Generate search query for company + decision makers ===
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
    
    # ✅ Sanitize the output
    if query.startswith('"') and query.endswith('"'):
        query = query[1:-1]
    query = query.replace('\n', ' ').strip()
    print("suggested queries:", query)
    return query

# === Search DuckDuckGo ===
def search_duckduckgo_playwright(query, max_results=3):
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # Use headless=True later
        page = browser.new_page()
        page.goto("https://duckduckgo.com/")
        
        # Perform the search
        page.fill('input[name="q"]', query)
        page.keyboard.press("Enter")
        page.wait_for_timeout(4000)  # Let results load

        # Select only real results (external URLs)
        result_links = page.locator('[data-testid="result-title-a"]').all()

        for link in result_links[:max_results]:
            title = link.inner_text().strip()
            href = link.get_attribute("href")

            if href and href.startswith("http"):
                results.append({"title": title, "link": href})

        browser.close()

    print("✅ FINAL RESULTS:")
    for r in results:
        print(r)

    return results

# === Scrape a page's paragraph text ===
def scrape_page_playwright(url):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=15000)  # increase timeout for slow pages
            page.wait_for_timeout(3000)

            # Extract all visible paragraph text
            content = page.content()
            soup = BeautifulSoup(content, "html.parser")
            paragraphs = soup.find_all("p")
            text = "\n".join(p.get_text() for p in paragraphs if p.get_text().strip())
            browser.close()
            return text
    except Exception as e:
        print(f"❌ Scraping error: {e}")
        return ""

# === Use GPT to extract people info from page ===
def gpt_extract_people_info(company, page_text, source_title):
    prompt = f"""
Company: {company}

Web Source: {source_title}

Content:
{page_text}

Extract any mention of key decision makers, such as founders, CEOs, directors, or executives related to the company above. Summarize their role and any public profile information you find.
"""
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You extract executive and leadership information from articles."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content.strip()

def gpt_summarize_findings(company, all_summaries):
    joined = "\n\n".join(all_summaries)
    prompt = f"""
Based on the following summaries from multiple web sources, provide a clear, concise final summary identifying the most likely key decision makers of the company.

Company: {company}

Summaries:
{joined}

Return a single paragraph summary identifying roles (e.g. CEO, founder), names, and any useful public info (e.g. LinkedIn, Tech in Asia, quotes, founding year).
"""
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You consolidate findings about company leadership."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content.strip()

# === Process one company record ===
def process_company(record):
    print(f"\n🔍 Searching for: {record['entity_name']}")
    query = generate_search_query(record["entity_name"])
    results = semantic_search(query, top_k=3)

    summaries = []
    for result in results:
        text = result["text"]
        summary = gpt_extract_people_info(record["entity_name"], text, result["meta"]["source"])
        summaries.append(f"[{result['meta']['source']}]\n{summary}")
        time.sleep(1)

    final_summary = gpt_summarize_findings(record["entity_name"], summaries) if summaries else "No relevant data found."

    return {
        "company": record,
        "summaries": summaries,
        "final_summary": final_summary
    }

# === Main batch run ===
if __name__ == "__main__":
    acra_records = load_acra_csv(ACRA_CSV)
    batch = acra_records[5:6]  # Limit batch size for testing

    results = []
    for company in batch:
        data = process_company(company)
        results.append(data)

    # Display
    for entry in results:
        print(f"\n📦 {entry['company']['entity_name']}")
        print("🧾 Final Summary:")
        print(entry["final_summary"])
        print("\n🔍 Individual Findings:")
        for s in entry['summaries']:
            print(f"{s}\n{'-'*40}")
