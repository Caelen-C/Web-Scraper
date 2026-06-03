# modules/summarizer.py

import openai
import os
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

client = openai.OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("DEEPSEEK_BASE_URL")
)

def summarize_text(text: str):
    prompt = f"""
    Summarize the following text. Focus on listing any names, titles, or departments mentioned:

    {text[:3500]}  # limit for token safety
    """

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )

    return response.choices[0].message.content.strip()
