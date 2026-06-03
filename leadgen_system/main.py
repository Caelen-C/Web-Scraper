# main.py

import csv
from modules.query_generator import generate_queries, get_org_desc 
from modules.search_executor import run_search
from modules.page_scraper import scrape_page
from modules.summarizer import summarize_text
from modules.entity_extractor import extract_entities
from modules.contact_info_finder import find_contact_info
from modules.presence_detector import detect_online_presence

def main(organization: str):
    final_results = {}

    print(f"🔍 Starting lead discovery for: {organization}")

    # Step 0: Check if company has meaningful online presence
    presence_check = detect_online_presence(organization)
    print(f"🌐 Online presence check: {presence_check['confidence_score']}/5 - {presence_check['recommendation']}")
    
    if presence_check['evidence']:
        for evidence in presence_check['evidence']:
            print(f"   • {evidence}")
    
    if not presence_check['has_presence']:
        print(f"⏭️  Skipping {organization} - insufficient online presence")
        return {"status": "skipped", "reason": "no_online_presence", "evidence": presence_check['evidence']}

    # Step 1: Generate search queries
    queries = generate_queries(organization)
    print(f"✅ Generated Queries: {queries}")

    # org_desc = get_org_desc(organization)
    # print(f"Generated org desc: {org_desc}")

    for query in queries:
        print(f"\n🔎 Searching for: {query}")
        # runs search query with brave API and performs semantic filtering
        results = run_search(query, organization)

        for result in results:
            print(f"📰 Scraping: {result['title']} - {result['url']}")
            # scrapes using trafilatura
            page_text = scrape_page(result['url'])
            if not page_text:
                continue

            print("Pre extracted entities: ", page_text)
            # extracts entities from page content using GPT
            entities = extract_entities(page_text)
            print(f"🧠 Extracted Entities: {entities}")

            for person in entities:
                if person['name'] not in final_results:
                    final_results[person['name']] = []    
                final_results[person['name']].append(person['titles'])
                # searches for contacts for provided person and uses regex to detect for contact info
                contact = find_contact_info(person['name'], organization)
                print(f"📬 Contact Info for {person['name']}: {contact}")
                if contact:
                    final_results[person['name']].append(contact)

    return final_results

if __name__ == "__main__":
    ACRA_CSV = r"C:\Users\CaelenChin\Downloads\EntitiesRegisteredwithACRA.csv"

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
    
    acra_records = load_acra_csv(ACRA_CSV)
    batch = acra_records[123466:123467]  # Limit batch size for testing

    results = {}
    for company in batch:
        # info = main(company['entity_name'])
        info = main("LOVE, BONITO")
        results[company['entity_name']] = info
    
    print("FINAL FINDINGS")
    print(results)