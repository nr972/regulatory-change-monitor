from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from rcm_app.scrapers.web_generic import WebGenericScraper

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture
def scraped_html():
    return (FIXTURES_DIR / "scraped_page.html").read_text()


@pytest.mark.asyncio
async def test_web_generic_scraper(scraped_html):
    scraper = WebGenericScraper()

    mock_response = AsyncMock()
    mock_response.text = scraped_html
    mock_response.raise_for_status = lambda: None

    config = {
        "article_selector": "article.news-item",
        "title_selector": "h2 a",
        "link_selector": "h2 a",
        "summary_selector": "p.summary",
        "date_selector": ".date",
        "date_format": "%B %d, %Y",
    }

    with patch("rcm_app.scrapers.web_generic.httpx.AsyncClient") as MockClient:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

        updates = await scraper.fetch("https://cppa.ca.gov/announcements/", config)

    assert len(updates) == 2

    first = updates[0]
    assert "CCPA Enforcement Guidelines" in first.title
    assert first.summary is not None
    assert "data deletion" in first.summary
    assert first.published_at is not None
    assert first.published_at.month == 2
    assert first.published_at.day == 15


@pytest.mark.asyncio
async def test_web_generic_no_config():
    scraper = WebGenericScraper()
    updates = await scraper.fetch("https://example.com", config=None)
    assert updates == []
