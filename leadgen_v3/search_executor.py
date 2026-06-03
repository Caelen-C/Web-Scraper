# === search_executor.py ===
import os
import time
import requests
from sentence_transformers import SentenceTransformer, util
from dotenv import load_dotenv

load_dotenv()

BRAVE_KEY = os.getenv("BRAVE_KEY")
model = SentenceTransformer("intfloat/e5-small-v2")

TRUSTED_DOMAINS = [
    "linkedin.com", "techinasia.com", "crunchbase.com", "businesstimes.com.sg",
    "straitstimes.com", "dealstreetasia.com", "nebulastree.com"
]


def generate_queries(company):
    return [
        f"{company} founder OR ceo OR leadership site:{domain}"
        for domain in TRUSTED_DOMAINS
    ]


def semantic_filter(results, org_description, top_k=5, threshold=0.5):
    if not results or not org_description:
        return []

    org_embedding = model.encode(org_description, convert_to_tensor=True)
    scored = []
    for r in results:
        content = f"{r.get('title', '')} {r.get('description', '')}".strip()
        if not content:
            continue
        content_embedding = model.encode(content, convert_to_tensor=True)
        score = util.cos_sim(org_embedding, content_embedding).item()
        scored.append((score, r))

    filtered = [r for score, r in sorted(scored, key=lambda x: x[0], reverse=True) if score >= threshold]
    return filtered[:top_k]


def run_search(company, org_description):
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_KEY
    }
    results = []

    for query in generate_queries(company):
        time.sleep(1)
        params = {"q": query, "count": 10}
        try:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            for result in data.get("web", {}).get("results", []):
                results.append(result)
        except Exception as e:
            print(f"❌ Brave search failed for query: {query}\n{e}")

    seen = set()
    unique_results = []
    for r in results:
        url = r.get("url")
        if url and url not in seen:
            seen.add(url)
            unique_results.append(r)

    filtered = semantic_filter(unique_results, org_description)

    return [{"title": r["title"], "url": r["url"]} for r in filtered]
