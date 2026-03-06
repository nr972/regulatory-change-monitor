import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from rcm_app.scrapers.federal_register import FederalRegisterScraper

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


@pytest.fixture
def fr_json():
    return (FIXTURES_DIR / "federal_register.json").read_text()


@pytest.mark.asyncio
async def test_federal_register_scraper(fr_json):
    scraper = FederalRegisterScraper()

    mock_response = MagicMock()
    mock_response.text = fr_json
    mock_response.json.return_value = json.loads(fr_json)
    mock_response.raise_for_status = MagicMock()

    with patch("rcm_app.scrapers.federal_register.httpx.AsyncClient") as MockClient:
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        MockClient.return_value.__aenter__ = AsyncMock(return_value=mock_client)
        MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

        updates = await scraper.fetch(
            "https://www.federalregister.gov/api/v1/documents.json",
            config={"topics": ["cybersecurity"]},
        )

    assert len(updates) == 2

    first = updates[0]
    assert first.external_id == "fr-2026-04001"
    assert "Cybersecurity Risk Management" in first.title
    assert first.document_type == "proposed_rule"
    assert first.regulatory_body == "Securities and Exchange Commission"
    assert first.published_at is not None
    assert "cybersecurity" in first.topics

    second = updates[1]
    assert second.external_id == "fr-2026-03890"
    assert second.document_type == "final_rule"
    assert "Office of Management and Budget" in second.regulatory_body
