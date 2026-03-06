"""California regulatory scraper.

Scrapes the California Privacy Protection Agency (CPPA) and other
CA regulatory sources for privacy and data protection updates.
"""

import logging

from rcm_app.scrapers.web_generic import WebGenericScraper
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)

# Default CSS selectors for CPPA news page
DEFAULT_CA_CONFIG = {
    "article_selector": "article, .news-item, .post",
    "title_selector": "h2 a, h3 a, .title a",
    "link_selector": "h2 a, h3 a, .title a",
    "summary_selector": ".excerpt, .summary, p",
    "date_selector": ".date, time, .post-date",
    "date_format": "%B %d, %Y",
}


class CaliforniaScraper(BaseScraper):
    """Scraper for California regulatory sources.

    Uses the generic web scraper with CA-specific defaults.
    Config can override any of the default CSS selectors.
    """

    def __init__(self):
        self._web = WebGenericScraper()

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        merged_config = {**DEFAULT_CA_CONFIG, **(config or {})}
        updates = await self._web.fetch(url, merged_config)

        for update in updates:
            update.regulatory_body = update.regulatory_body or "California Privacy Protection Agency (CPPA)"
            if not update.external_id.startswith("ca-"):
                update.external_id = f"ca-{update.external_id}"

        logger.info("Fetched %d entries from California source: %s", len(updates), url)
        return updates
