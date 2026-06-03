# === config.py ===
MAX_SEARCH_RESULTS = 3
MAX_TOKENS_PER_PAGE = 2000
HEADLESS = False

# === search_extract_summarize.py ===
import os, time
import re
from collections import defaultdict
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from openai import OpenAI

api_key = os.getenv('api_key')
client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

# --- Step 1: Generate Multiple Search Queries ---
def generate_search_queries(company):
    return [
        f"{company} CEO OR founder OR director site:linkedin.com",
        f"{company} leadership OR executive team site:{company.lower().replace(' ', '')}.com",
        f"{company} key people OR management site:techinasia.com OR site:crunchbase.com",
        f"{company} management team site:dealstreetasia.com OR site:medium.com",
        f"{company} board of directors OR leadership site:straitstimes.com OR site:businesstimes.com.sg",
    ]

# --- Step 1.5: Generate Contact Info Queries ---
def generate_person_contact_queries(name, company):
    return [
        f"{name} {company} email OR contact OR LinkedIn site:linkedin.com OR site:crunchbase.com",
        f"{name} {company} profile site:about.me OR site:medium.com",
        f"{name} {company} speaker site:eventbrite.com OR site:conference.com",
        f"{name} {company} phone OR whatsapp OR telegram"
    ]

# --- Step 2: Search with DuckDuckGo ---
def search_duckduckgo(query):
    print(f"🔍 Searching: {query}")
    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=HEADLESS)
        page = browser.new_page()
        page.goto("https://duckduckgo.com")
        page.fill('input[name="q"]', query)
        page.keyboard.press("Enter")
        page.wait_for_timeout(4000)
        links = page.locator('[data-testid="result-title-a"]').all()
        for link in links[:MAX_SEARCH_RESULTS]:
            title = link.inner_text().strip()
            href = link.get_attribute("href")
            if href and href.startswith("http"):
                results.append({"title": title, "url": href})
        browser.close()
    return results

# --- Step 3: Scrape a Page ---
def scrape_page(url):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=HEADLESS)
            context = browser.new_context(ignore_https_errors=True)
            page = context.new_page()
            page.goto(url, timeout=15000)
            page.wait_for_timeout(3000)
            html = page.content()
            browser.close()
        soup = BeautifulSoup(html, "html.parser")
        meta = soup.find("meta", attrs={"name": "description"})
        title = soup.title.string if soup.title else ""
        headers = " ".join(h.get_text() for h in soup.find_all(["h1", "h2"]))
        paras = " ".join(p.get_text() for p in soup.find_all("p"))
        return f"{title}\n{headers}\n{meta['content'] if meta else ''}\n{paras}"
    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        return ""

# --- Step 4: Summarize One Page ---
def summarize_page(company, content, source):
    if company.lower() not in content.lower():
        return "No relevant information found."
    prompt = f"""
Company: {company}
Source: {source}

Content:
{content}

Extract the names, roles, and public information (e.g. LinkedIn, titles) of people associated with key leadership, founders, or directors of the company \"{company}\". If available, also include any public contact details such as LinkedIn URLs, email addresses, or other social/contact information related to the person. If none found, respond with "No relevant information found."
"""
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You extract key leadership and public contact info."},
            {"role": "user", "content": prompt}
        ]
    )
    return resp.choices[0].message.content.strip()

# --- Step 5: Summarize All Findings ---
def summarize_all(company, all_summaries):
    valid = [s for s in all_summaries if "No relevant information found." not in s]
    if not valid:
        return f"No relevant public information found for '{company}'."
    summaries_text = "\n\n".join(valid)
    prompt = f"""
Based on the following excerpts, summarize who the most likely decision makers are for the company below:

Company: {company}

{summaries_text}

Provide a final summary naming people and their roles (e.g. founder, CEO, director). If available, include any associated public contact information (e.g. email, LinkedIn, phone) found in the sources.
"""
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": "You consolidate and summarize company leadership and public contact information."},
            {"role": "user", "content": prompt}
        ]
    )
    return resp.choices[0].message.content.strip()

# --- Step 6: Discover Public Contact for Identified People ---
def enrich_people_contacts(people_names, company, max_attempts_per_person=3):
    enriched = []
    for name in people_names:
        print(f"\n🔍 Searching contact info for: {name}")
        queries = generate_person_contact_queries(name, company)
        attempts = 0
        found_info = False

        for query in queries:
            if found_info or attempts >= max_attempts_per_person:
                break

            try:
                results = search_duckduckgo(query)
                for result in results:
                    if found_info or attempts >= max_attempts_per_person:
                        break

                    content = scrape_page(result["url"])
                    if not content.strip():
                        continue

                    prompt = f"""
Individual: {name}
Company: {company}

Web Content:
{content}

Extract any public contact information available for this person (email, LinkedIn, phone number, etc). If none, say 'None found.'
"""
                    resp = client.chat.completions.create(
                        model="deepseek-chat",
                        messages=[
                            {"role": "system", "content": "You extract public contact information from content."},
                            {"role": "user", "content": prompt}
                        ]
                    )
                    result_text = resp.choices[0].message.content.strip()
                    enriched.append(f"Contact for {name}:\n{result_text}\n")
                    attempts += 1

                    if "None found" not in result_text:
                        found_info = True
                        break  # ✅ Stop if contact found

                    time.sleep(1)
            except Exception as e:
                print(f"❌ Error during contact enrichment for {name}: {e}")
                attempts += 1
                continue

        if not found_info:
            enriched.append(f"Contact for {name}: None found after {attempts} attempts.\n")

    return enriched


# --- Run Full Pipeline ---
def get_company_info(company):
    all_results = []
    queries = generate_search_queries(company)
    for query in queries:
        try:
            results = search_duckduckgo(query)
            for result in results:
                if result not in all_results:
                    all_results.append(result)
            time.sleep(2)
        except Exception as e:
            print(f"❌ Search error for query '{query}': {e}")
            continue

    print(f"\n🔎 Total unique links: {len(all_results)}")

    summaries = []
    names_found = set()
    for result in all_results:
        try:
            content = scrape_page(result["url"])
            if len(content.strip()) < 500:
                continue
            summary = summarize_page(company, content[:5000], result["title"])
            if summary != "No relevant information found.":
                summaries.append(f"[{result['title']} - {result['url']}]\n{summary}")
                names = extract_names_from_summary(summary, company)
                for name in names:
                    names_found.add(name)
            time.sleep(1)
        except Exception as e:
            print(f"❌ Error processing {result['url']}: {e}")
            continue

    final_summary = summarize_all(company, summaries)
    print("NAMES FOUND:", names_found)
    try:
        contact_enrichments = enrich_people_contacts(list(names_found), company)
    except Exception as e:
        print(f"❌ Error enriching contacts: {e}")
        contact_enrichments = []

    return final_summary, summaries, contact_enrichments

def extract_names_from_summary(summary, company):
    prompt = f"""
Company: {company}

Summary Text:
{summary}

Extract only the full names of individuals identified as key decision makers (e.g. founders, CEOs, directors) in the summary above. Return just a comma-separated list of names.
"""
    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "You extract person names only."},
                {"role": "user", "content": prompt}
            ]
        )
        names_raw = resp.choices[0].message.content.strip()
        return [name.strip() for name in names_raw.split(",") if len(name.strip().split()) >= 2]
    except Exception as e:
        print(f"❌ Name extraction failed: {e}")
        return []

# --- CLI Test ---
if __name__ == "__main__":
    company = input("Enter company name: ")
    final, pages, contacts = get_company_info(company)
    print("\n✅ Final Summary:\n", final)
    print("\n🔍 Raw Sources:")
    for s in pages:
        print("-"*40, "\n", s)
    print("\n📇 Contact Info:")
    for c in contacts:
        print(c)
