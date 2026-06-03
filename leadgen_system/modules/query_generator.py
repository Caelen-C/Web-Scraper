# modules/query_generator.py

import openai
import os
from dotenv import load_dotenv
import requests

load_dotenv()  # Load environment variables from .env file

BRAVE_KEY = os.getenv("BRAVE_KEY")

client = openai.OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL")
)

from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")  # Or your preferred one

# try to get description fro offical sources via web search and scrape
def search_org_description(org_name: str, max_len: int = 500) -> str:
    """
    Uses Brave search to get a basic description of an organization.
    Returns a string summary, ideally from the snippet of the top search result.
    """
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_KEY
    }
    params = {
        "q": f"{org_name} company profile OR about OR overview",
        "count": 3
    }

    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        results = data.get("web", {}).get("results", [])

        if results:
            # Prefer official-looking domains or those with descriptive snippets
            for result in results:
                snippet = result.get("description") or result.get("snippet")
                if snippet and len(snippet) > 50:
                    return snippet[:max_len].strip()

        return f"No clear description found for {org_name}."

    except Exception as e:
        return f"Error retrieving description for {org_name}: {str(e)}"

# try to generate inferred desc using the company name using LLM
def infer_org_desc(org_name: str):
    prompt = f"""Given the company name "{org_name}", write a short general description assuming it's a business entity. 
If known, include what the company might do based on common naming patterns or industry hints."""
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Could not infer description for {org_name}: {e}"

def get_org_desc(org_name: str):
    infer = infer_org_desc(org_name)
    if infer and "Could not infer" not in infer:
        return infer
    print("Error inferring Org Desc")

    search = search_org_description(org_name)
    if search and "Error retrieving" not in search and "No clear description" not in search:
        return search
    print("Error Searching for Org Desc")

    return org_name  # fallback value

def generate_queries(org_name: str):
    prompt = f"""
    Generate 5 effective Brave search queries (just the query string, no explanation) to discover names and roles of decision makers at "{org_name}".
    Avoid generic terms. Target leadership team pages or directory listings. Output only the query.
    """

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5
    )

    queries = response.choices[0].message.content.strip().split("\n")
    return [q.strip("• ") for q in queries if q.strip()]

# query prompt to try:
# Generate queries that include terms like "executive team", "board of directors", "leadership", "management", or "site:ntuc.org.sg"