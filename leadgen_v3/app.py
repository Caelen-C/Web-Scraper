# === cli_extract_company_info.py ===
import csv
import time
import os
from search_executor import run_search
from extract_summary import extract_info_from_urls

# === Configuration ===
ACRA_CSV = r"C:\Users\CaelenChin\Downloads\EntitiesRegisteredwithACRA.csv"  # path to your ACRA CSV
OUTPUT_CSV = "output_summary.csv"

# === Load ACRA Records ===
def load_acra_csv(path):
    records = []
    with open(path, newline='', encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            records.append({
                "uen": row.get("uen"),
                "entity_name": row.get("entity_name"),
                "entity_type": row.get("entity_type_desc"),
                "issue_date": row.get("uen_issue_date"),
                "address": row.get("reg_street_name"),
                "postal": row.get("reg_postal_code")
            })
    return records

# === Main CLI Processor ===
def process_companies(records, start=0, end=5):
    output = []
    for record in records[start:end]:
        # company = record["entity_name"]
        company = "NTUC"
        print(f"\n\U0001F50D Searching for: {company}")

        # 1. Generate search and filter results
        results = run_search(company, org_description=company)

        # 2. Extract key people & contact info
        summary, people = extract_info_from_urls(company,  results)

        output.append({
            "uen": record["uen"],
            "company": company,
            "summary": summary,
            "people_found": "; ".join(people) if people else "None"
        })

        time.sleep(2)

    return output

# === Save to CSV ===
def save_output_csv(data, filename):
    keys = data[0].keys()
    with open(filename, "w", newline='', encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(data)

# === Entrypoint ===
if __name__ == "__main__":
    records = load_acra_csv(ACRA_CSV)
    results = process_companies(records, start=126969, end=126970)  # Adjust range as needed
    save_output_csv(results, OUTPUT_CSV)
    print("\n✅ Done. Results saved to:", OUTPUT_CSV)
