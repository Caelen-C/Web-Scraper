# modules/page_scraper.py
from trafilatura import fetch_url, extract
from playwright.sync_api import sync_playwright

def scrape_page(url, DEBUG=False):

    downloaded = fetch_url(url)
    content = extract(downloaded, include_comments=False, include_tables=False, with_metadata=True, favor_recall=True) if downloaded else None

    if content and len(content.strip()) > 300:
        return content

    # Fallback if content is too short
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(ignore_https_errors=True)
            page = context.new_page()
            page.goto(url, timeout=15000)
            page.wait_for_timeout(3000)
            html = page.content()
            browser.close()
    except Exception as e:
        print(f"❌ Fallback scraping failed: {e}")
        return None

    # Basic HTML cleanup if needed
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(p.get_text() for p in soup.find_all("p"))
    if "enable javascript" in text.lower() or "privacy policy" in text.lower():
        return None
    if DEBUG:
        print(f"[DEBUG] Scraped: {text[:300]}")
    return text if len(text.strip()) > 300 else None

