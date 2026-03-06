"""UK regulatory source scraper.

Handles RSS feeds from UK regulatory bodies: legislation.gov.uk, ICO, FCA.
"""

import logging

from rcm_app.scrapers.rss import RssScraper
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)

# Map common UK source URLs to their regulatory body names
UK_BODY_HINTS = {
    "ico.org.uk": "Information Commissioner's Office (ICO)",
    "fca.org.uk": "Financial Conduct Authority (FCA)",
    "legislation.gov.uk": "UK Parliament",
}


class UKLegislationScraper(BaseScraper):
    """Scraper for UK regulatory sources via RSS feeds.

    Works with legislation.gov.uk Atom feeds, ICO blog RSS, and FCA news feeds.
    The URL should point to the appropriate RSS/Atom feed.
    """

    def __init__(self):
        self._rss = RssScraper()

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        updates = await self._rss.fetch(url, config)

        # Infer regulatory body from URL
        body = config.get("regulatory_body") if config else None
        if not body:
            for hint_url, hint_body in UK_BODY_HINTS.items():
                if hint_url in url:
                    body = hint_body
                    break

        for update in updates:
            update.regulatory_body = update.regulatory_body or body or "UK Government"
            if not update.external_id.startswith("uk-"):
                update.external_id = f"uk-{update.external_id}"

        logger.info("Fetched %d entries from UK source: %s", len(updates), url)
        return updates
