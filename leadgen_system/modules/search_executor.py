# modules/search_executor.py

import os
import requests
import time
from sentence_transformers import SentenceTransformer, util

BRAVE_KEY = os.getenv("BRAVE_KEY")

# Load model globally once (fast & efficient)
model = SentenceTransformer("intfloat/e5-small-v2")

def semantic_filter(results, company: str, top_k=5, threshold=0.6):
    if not results or not company:
        return []

    # Task-oriented prompt
    intent = f"Find public info about leadership and key decision makers at {company}"
    intent_embedding = model.encode(intent, convert_to_tensor=True)

    scored = []
    for r in results:
        content = f"{r.get('title', '')} {r.get('description', '')} {r.get('url', '')}".strip()
        if not content:
            continue
        content_embedding = model.encode(content, convert_to_tensor=True)
        score = util.cos_sim(intent_embedding, content_embedding).item()
        scored.append((score, r))

    # Debug output
    for score, r in sorted(scored, key=lambda x: x[0], reverse=True):
        print(f"[DEBUG] Score: {score:.2f} | Title: {r['title']} | URL: {r['url']}")

    filtered = [r for score, r in sorted(scored, key=lambda x: x[0], reverse=True) if score >= threshold]
    return filtered[:top_k]


def run_search(query, company):
    time.sleep(2)
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_KEY
    }
    params = {
        "q": query,
        "count": 10  # get more results for semantic filtering
    }

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()

    data = response.json()
    web_results = data.get("web", {}).get("results", [])

    filtered = semantic_filter(web_results, company)
    
    return [
        {
            "title": result["title"],
            "url": result["url"]
        }
        for result in filtered
    ]

