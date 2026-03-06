"""Federal Register API scraper.

Uses the public Federal Register API (https://www.federalregister.gov/developers/documentation/api/v1)
to fetch regulatory documents filtered by topic and agency.
"""

import logging
from datetime import datetime, timezone

import httpx

from rcm_app.config import settings
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)

API_BASE = "https://www.federalregister.gov/api/v1/documents.json"


class FederalRegisterScraper(BaseScraper):
    """Scraper for the Federal Register API."""

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        config = config or {}
        params = {
            "per_page": config.get("per_page", 20),
            "order": "newest",
            "fields[]": [
                "title",
                "abstract",
                "document_number",
                "html_url",
                "publication_date",
                "agencies",
                "type",
                "topics",
                "full_text_xml_url",
            ],
        }

        # Apply filters from config
        if config.get("agencies"):
            params["conditions[agencies][]"] = config["agencies"]
        if config.get("topics"):
            params["conditions[topics][]"] = config["topics"]
        if config.get("type"):
            params["conditions[type][]"] = config["type"]

        headers = {"User-Agent": settings.scrape_user_agent}
        async with httpx.AsyncClient(timeout=settings.scrape_timeout_seconds) as client:
            response = await client.get(API_BASE, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()

        results = data.get("results", [])
        updates: list[RawUpdate] = []

        for doc in results:
            doc_number = doc.get("document_number", "")
            if not doc_number:
                continue

            agencies = doc.get("agencies", [])
            agency_names = [a.get("name", "") for a in agencies if a.get("name")]
            regulatory_body = "; ".join(agency_names) if agency_names else None

            doc_type = _normalize_doc_type(doc.get("type", ""))

            published_at = None
            pub_date = doc.get("publication_date")
            if pub_date:
                try:
                    published_at = datetime.strptime(pub_date, "%Y-%m-%d").replace(
                        tzinfo=timezone.utc
                    )
                except ValueError:
                    pass

            topics = doc.get("topics", []) or []

            updates.append(
                RawUpdate(
                    external_id=f"fr-{doc_number}",
                    title=doc.get("title", "Untitled"),
                    url=doc.get("html_url", ""),
                    summary=doc.get("abstract"),
                    published_at=published_at,
                    regulatory_body=regulatory_body,
                    document_type=doc_type,
                    topics=topics,
                )
            )

        logger.info("Fetched %d documents from Federal Register API", len(updates))
        return updates


def _normalize_doc_type(raw_type: str) -> str:
    """Normalize Federal Register document type to our taxonomy."""
    mapping = {
        "Rule": "final_rule",
        "Proposed Rule": "proposed_rule",
        "Notice": "notice",
        "Presidential Document": "executive_order",
    }
    return mapping.get(raw_type, raw_type.lower().replace(" ", "_"))
