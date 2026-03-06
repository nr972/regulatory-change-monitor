from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from rcm_app.scrapers.rss import RssScraper

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture
def rss_xml():
    return (FIXTURES_DIR / "rss_feed.xml").read_text()


@pytest.mark.asyncio
async def test_rss_scraper_parses_feed(rss_xml):
    scraper = RssScraper()

    mock_response = AsyncMock()
    mock_response.text = rss_xml
    mock_response.raise_for_status = lambda: None

    with patch("rcm_app.scrapers.rss.httpx.AsyncClient") as MockClient:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

        updates = await scraper.fetch("https://example.gov/feed")

    assert len(updates) == 3

    first = updates[0]
    assert first.external_id == "https://example.gov/doc/2026-001"
    assert "Cybersecurity Incident Reporting" in first.title
    assert first.published_at is not None
    assert "cybersecurity" in first.topics
    assert "incident-reporting" in first.topics

    second = updates[1]
    assert "AI Transparency" in second.title
    assert second.full_text is not None
    assert "disclosure requirements" in second.full_text


@pytest.mark.asyncio
async def test_rss_scraper_empty_feed():
    scraper = RssScraper()
    empty_feed = '<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'

    mock_response = AsyncMock()
    mock_response.text = empty_feed
    mock_response.raise_for_status = lambda: None

    with patch("rcm_app.scrapers.rss.httpx.AsyncClient") as MockClient:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

        updates = await scraper.fetch("https://example.gov/empty")

    assert updates == []
