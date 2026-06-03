# === extract_summary.py ===
import time
import re
import requests
from bs4 import BeautifulSoup
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL")
)


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
}

def scrape_text(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        text = " ".join(p.get_text() for p in soup.find_all("p"))
        return text.strip()
    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        return ""


def extract_info_from_urls(company, results):
    summaries = []
    people_found = set()

    for r in results:
        url = r["url"]
        content = scrape_text(url)
        if len(content.split()) < 50:
            continue

        prompt = f"""
Extract the names and roles (e.g. CEO, founder) of any key decision makers associated with the company below, based on the webpage content. If available, include any public contact info like LinkedIn or email.

Company: {company}
URL: {url}

Content:
{content[:2000]}
"""
        try:
            resp = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "You extract leadership information from websites."},
                    {"role": "user", "content": prompt}
                ]
            )
            summary = resp.choices[0].message.content.strip()
            summaries.append(summary)
            names = re.findall(r"([A-Z][a-z]+\s[A-Z][a-z]+)", summary)
            for name in names:
                people_found.add(name)
            time.sleep(1)
        except Exception as e:
            print(f"❌ GPT extraction failed for {url}: {e}")

    # Final consolidation
    final_prompt = f"""
Given the following summaries of people associated with {company}, provide a concise paragraph identifying known decision makers, their roles, and any contact info found (e.g. LinkedIn, email).

Summaries:
{chr(10).join(summaries)}
"""
    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "You consolidate extracted company leadership and contact info."},
                {"role": "user", "content": final_prompt}
            ]
        )
        final_summary = resp.choices[0].message.content.strip()
    except Exception as e:
        print(f"❌ Final summarization failed: {e}")
        final_summary = "No final summary generated."

    return final_summary, list(people_found)
