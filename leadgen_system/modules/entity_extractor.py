# modules/entity_extractor.py

import openai
import re
import os
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

client = openai.OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL")
)

from collections import defaultdict

def aggregate_entities_by_name(entities):
    name_to_titles = defaultdict(set)

    for entry in entities:
        name = entry.get("name")
        title = entry.get("title")
        if name and title:
            name_to_titles[name].add(title)

    # Return combined records
    return [{"name": name, "titles": list(titles)} for name, titles in name_to_titles.items()]

def extract_entities(summary: str):
    prompt = f"""
    You are an information extraction assistant. Your job is to extract all people mentioned in the following text, along with any title or role given.

    Extract even if only the title is known (e.g., "Director of X" without a name). Use the format:

    [
    {{ "name": "Su-Yee Chan", "title": "Chief Executive Officer" }},
    {{ "name": null, "title": "Director of Strategy" }}
    ]
    ONLY return the JSON array. Do not include any explanation or text.
    Here is the text:
    {summary[:3500]}
    """

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2
    )

    try:
        import json
        content = json.loads(response.choices[0].message.content.strip())
        return aggregate_entities_by_name(content)
    except:
        return []
