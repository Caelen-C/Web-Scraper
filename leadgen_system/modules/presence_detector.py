import os
import requests
import time
from dotenv import load_dotenv

load_dotenv()

BRAVE_KEY = os.getenv("BRAVE_KEY")

def detect_online_presence(company_name: str, threshold_score=3):
    """
    Detect if a company has meaningful online presence before running full pipeline.
    Returns (has_presence: bool, confidence_score: int, evidence: list)
    """
    
    evidence = []
    score = 0
    
    # Test 1: Exact company name search
    exact_results = _search_exact_company(company_name)
    if exact_results:
        score += 2
        evidence.append(f"Found {len(exact_results)} exact name matches")
        
        # Check for official website indicators
        for result in exact_results[:3]:
            url = result.get('url', '').lower()
            title = result.get('title', '').lower()
            
            # Official website indicators
            if any(indicator in url for indicator in ['.com.sg', '.sg', company_name.lower().replace(' ', '')]):
                score += 2
                evidence.append("Found potential official website")
                break
                
            # News/media coverage indicators  
            if any(indicator in url for indicator in ['news', 'press', 'article', 'business']):
                score += 1
                evidence.append("Found news/media coverage")
    
    # Test 2: Check for Singapore-specific presence
    sg_results = _search_singapore_specific(company_name)
    if sg_results:
        score += 1
        evidence.append("Found Singapore-specific mentions")
    
    # Test 3: Leadership/team search
    leadership_results = _search_leadership(company_name)
    if leadership_results:
        score += 2
        evidence.append("Found leadership information")
    
    has_presence = score >= threshold_score
    
    return {
        'has_presence': has_presence,
        'confidence_score': score,
        'evidence': evidence,
        'recommendation': 'proceed' if has_presence else 'skip'
    }

def _search_exact_company(company_name: str):
    """Search for exact company name matches"""
    query = f'"{company_name}"'
    return _brave_search(query, count=5)

def _search_singapore_specific(company_name: str):
    """Search for Singapore-specific mentions"""
    query = f'"{company_name}" Singapore site:sg'
    return _brave_search(query, count=3)

def _search_leadership(company_name: str):
    """Quick check for leadership information"""
    query = f'"{company_name}" CEO OR director OR founder'
    return _brave_search(query, count=3)

def _brave_search(query: str, count=5):
    """Execute Brave search with rate limiting"""
    time.sleep(1)  # Rate limiting
    
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_KEY
    }
    params = {
        "q": query,
        "count": count
    }
    
    try:
        response = requests.get(url, headers=headers, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get("web", {}).get("results", [])
    except Exception as e:
        print(f"Search error for '{query}': {e}")
        return []