"""New York regulatory scraper.

Scrapes the NY Department of Financial Services (DFS) and other
NY regulatory sources for cybersecurity and data protection updates.
"""

import logging

from rcm_app.scrapers.web_generic import WebGenericScraper
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)

# Default CSS selectors for NY DFS news
DEFAULT_NY_CONFIG = {
    "article_selector": "article, .news-item, .post, .press-release",
    "title_selector": "h2 a, h3 a, .title a",
    "link_selector": "h2 a, h3 a, .title a",
    "summary_selector": ".excerpt, .summary, p",
    "date_selector": ".date, time, .post-date",
    "date_format": "%B %d, %Y",
}


class NewYorkScraper(BaseScraper):
    """Scraper for New York regulatory sources.

    Uses the generic web scraper with NY-specific defaults.
    Config can override any of the default CSS selectors.
    """

    def __init__(self):
        self._web = WebGenericScraper()

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        merged_config = {**DEFAULT_NY_CONFIG, **(config or {})}
        updates = await self._web.fetch(url, merged_config)

        for update in updates:
            update.regulatory_body = update.regulatory_body or "NY Department of Financial Services (DFS)"
            if not update.external_id.startswith("ny-"):
                update.external_id = f"ny-{update.external_id}"

        logger.info("Fetched %d entries from New York source: %s", len(updates), url)
        return updates
