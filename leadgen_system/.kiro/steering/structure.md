# Project Structure

## Root Directory

```
├── main.py              # Entry point and orchestration logic
├── .env                 # Environment variables and API keys
├── README.md            # Project documentation
├── configs/             # Configuration files (currently empty)
├── data/                # Data storage directory (currently empty)
└── modules/             # Core functionality modules
```

## Modules Directory

Each module handles a specific aspect of the lead discovery pipeline:

```
modules/
├── query_generator.py      # Generate search queries using LLM
├── search_executor.py      # Execute searches via Brave API + semantic filtering
├── page_scraper.py         # Web content extraction (Trafilatura + Playwright)
├── entity_extractor.py     # Extract people/roles from text using LLM
├── contact_info_finder.py  # Find contact information via targeted searches
├── summarizer.py           # Text summarization (currently unused)
└── __pycache__/           # Python bytecode cache
```

## Code Organization Patterns

### Module Structure

- Each module is self-contained with specific responsibility
- Environment loading handled per module using `python-dotenv`
- OpenAI client initialization follows consistent pattern
- Error handling with fallback strategies

### Data Flow

1. `main.py` orchestrates the entire pipeline
2. `query_generator.py` creates targeted search queries
3. `search_executor.py` performs searches and semantic filtering
4. `page_scraper.py` extracts content from URLs
5. `entity_extractor.py` identifies people and roles
6. `contact_info_finder.py` attempts to find contact details

### Naming Conventions

- Snake_case for files, functions, and variables
- Descriptive module names reflecting functionality
- Clear separation between data processing and API interaction logic
