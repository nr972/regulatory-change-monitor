# CLAUDE.md — Regulatory Change Monitor

## Project Overview

Regulatory Change Monitor & Impact Assessor (Project #9 in the Legal Quant portfolio). Monitors regulatory developments across jurisdictions (privacy, cybersecurity, AI, data protection), matches them against a company profile, and generates impact assessments with recommended actions.

See `PROJECT.md` for full requirements and `PORTFOLIO_STANDARDS.md` for portfolio-wide patterns.

## Package Naming

This project uses the `rcm_` prefix to avoid module collisions across the portfolio:
- Backend: `rcm_app/` (entry point: `uvicorn rcm_app.main:app`)
- Frontend: `rcm_frontend/` (entry point: `streamlit run rcm_frontend/app.py`)
- Imports: `from rcm_app.config import settings`
- pyproject.toml discovery: `include = ["rcm_app*", "rcm_frontend*"]`

## Architecture

**API-first:** FastAPI backend handles all logic. Streamlit is a thin HTTP client.

### Key layers
- **Data collection:** RSS feed parsing + web scraping for regulatory sources
- **Storage:** SQLAlchemy ORM with SQLite (prototype), designed for PostgreSQL migration
- **LLM integration:** Anthropic API (Claude) for relevance classification and impact assessment
- **Notifications:** Email and/or Slack for weekly summaries and high-impact alerts
- **Frontend:** Streamlit dashboard calling the FastAPI API

## Tech Stack

- Python 3.11+, FastAPI, Uvicorn
- SQLAlchemy 2.0 (mapped_column, DeclarativeBase)
- Pydantic v2 for request/response validation
- Anthropic SDK for LLM calls
- feedparser for RSS, BeautifulSoup4 for scraping
- httpx for async HTTP
- Streamlit for frontend
- pytest for testing

## Coding Conventions

- Type hints on all function signatures
- Pydantic models for all API request/response schemas
- SQLAlchemy 2.0 style (mapped_column, DeclarativeBase)
- FastAPI dependency injection for DB sessions
- Keep modules small and focused
- Minimum complexity for the current task — don't over-engineer
- Security: validate all inputs, sanitize scraped content, never log secrets

## Project Structure

```
rcm_app/                  # FastAPI backend
  main.py                 # App entry point, router mounting
  config.py               # Settings via pydantic-settings
  database.py             # SQLAlchemy engine, session, base
  models/                 # SQLAlchemy ORM models
  schemas/                # Pydantic request/response schemas
  routers/                # FastAPI route handlers
  services/               # Business logic (scraping, classification, assessment)
  scrapers/               # Source-specific scraper implementations
rcm_frontend/             # Streamlit frontend
  app.py                  # Main Streamlit app
  pages/                  # Multi-page Streamlit pages
data/
  sample/                 # Synthetic sample data for testing
tests/                    # pytest tests
start.sh                  # One-command launch (macOS/Linux)
start.bat                 # One-command launch (Windows)
Dockerfile                # API container
Dockerfile.railway        # Combined container for Railway
docker-compose.yml        # Local multi-service launch
railway.json              # Railway deployment config
railway_start.sh          # Railway startup script
pyproject.toml            # PEP 621 package config
```

## Dependency Classification

Core `[project.dependencies]` — required at runtime (installed by `pip install .` in Docker):
- fastapi, uvicorn, sqlalchemy, pydantic, pydantic-settings
- anthropic, feedparser, beautifulsoup4, httpx, requests
- streamlit

Dev `[project.optional-dependencies]` — testing/linting only:
- pytest, pytest-asyncio, ruff

## Security Considerations

- Validate and sanitize all scraped HTML content before storage
- Rate-limit outbound scraping requests; respect robots.txt
- Store API keys (Anthropic, Slack) only in environment variables, never in code
- Validate all user inputs via Pydantic; no raw SQL queries
- Sanitize any user-provided URLs before fetching
- Use Content Security Policy headers if serving HTML content
- Log scraping activity but never log secrets or API keys

## Deployment

Three-tier access model:
1. **Hosted** — Railway deployment, open a URL
2. **Local** — `./start.sh` or `start.bat`
3. **Docker** — `docker compose up`

## Git / Open-Source

- MIT License: `Copyright (c) 2026 Noam Raz and Pleasant Secret Labs`
- Never commit real company data; use `data/sample/` with synthetic data
- `.gitignore` excludes: `.env`, `data/real/`, `data/*.db`, `__pycache__/`
- PROJECT.md and PORTFOLIO_STANDARDS.md are gitignored (internal build context)
