# import requests
# from bs4 import BeautifulSoup
# import re
# from urllib.parse import urljoin

# def find_contact_info(name: str, org: str):
#     search_query = f'"{name}" "{org}" email contact site:signalhire.com OR site:linkedin.com'
#     base_url = "https://html.duckduckgo.com"
#     url = f"{base_url}/html?q={search_query}"

#     headers = {'User-Agent': 'Mozilla/5.0'}
#     res = requests.get(url, headers=headers)

#     soup = BeautifulSoup(res.text, 'html.parser')
#     links = soup.find_all('a', href=True)
#     print("LINKS HERE: ", links)

#     for link in links:
#         href = link['href']
#         absolute_url = urljoin(base_url, href)
#         try:
#             page = requests.get(absolute_url, headers=headers, timeout=5)
#             emails = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", page.text)
#             if emails:
#                 return list(set(emails))
#         except Exception as e:
#             print(f"Error fetching {absolute_url}: {e}")

#     return ["Not found"]

import requests
import re
import os
from dotenv import load_dotenv

load_dotenv()

BRAVE_API_KEY = os.getenv("BRAVE_KEY")  # replace with your real key

def find_contact_info(name: str, org: str):
    query = f'"{name}" "{org}" email OR contact site:linkedin.com OR site:signalhire.com'

    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_API_KEY
    }

    url = f"https://api.search.brave.com/res/v1/web/search?q={requests.utils.quote(query)}"

    try:
        res = requests.get(url, headers=headers)
        res.raise_for_status()
        data = res.json()

        # Loop through Brave search results
        for result in data.get("web", {}).get("results", []):
            link = result.get("url")
            if not link:
                continue
            try:
                page = requests.get(link, timeout=5)
                emails = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", page.text)
                if emails:
                    return list(set(emails))
            except requests.RequestException:
                continue

    except requests.RequestException as e:
        print(f"Brave API error: {e}")

    return ["Not found"]
