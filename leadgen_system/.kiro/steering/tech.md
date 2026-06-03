# Technology Stack

## Core Technologies

- **Python 3.x** - Primary programming language
- **OpenAI API** - AI/LLM services via DeepSeek endpoint
- **Brave Search API** - Web search functionality
- **Sentence Transformers** - Semantic similarity and filtering
- **Trafilatura** - Primary web content extraction
- **Playwright** - Fallback web scraping for dynamic content
- **BeautifulSoup** - HTML parsing and cleanup

## Key Libraries

```python
# AI/ML
openai
sentence-transformers

# Web scraping
trafilatura
playwright
beautifulsoup4
requests

# Data processing
csv (built-in)
json (built-in)
re (built-in)

# Environment
python-dotenv
```

## Configuration

- Environment variables stored in `.env` file
- API keys: `BRAVE_KEY`, `OPENAI_API_KEY`, `DEEPSEEK_BASE_URL`
- DeepSeek used as OpenAI-compatible endpoint

## Common Commands

```bash
# Install dependencies
pip install openai sentence-transformers trafilatura playwright beautifulsoup4 requests python-dotenv

# Install Playwright browsers
playwright install

# Run the application
python main.py
```

## Architecture Notes

- Modular design with separate modules for each major function
- Uses semantic similarity scoring for result filtering
- Implements fallback scraping strategies for robust content extraction
- Rate limiting implemented for API calls (2-second delays)
