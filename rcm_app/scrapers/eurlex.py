"""EUR-Lex scraper for EU regulatory developments.

Uses the EUR-Lex RSS/Atom feeds for recent documents in relevant policy areas.
"""

import logging

from rcm_app.scrapers.rss import RssScraper
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)


class EurLexScraper(BaseScraper):
    """Scraper for EUR-Lex content via RSS feeds.

    EUR-Lex provides RSS feeds for various document types. The URL should
    point to an appropriate EUR-Lex RSS feed URL. This scraper extends the
    generic RSS scraper with EUR-Lex-specific post-processing.
    """

    def __init__(self):
        self._rss = RssScraper()

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        updates = await self._rss.fetch(url, config)

        # Post-process: add regulatory body and normalize
        for update in updates:
            update.regulatory_body = update.regulatory_body or "European Union"
            # Prefix external_id to avoid collisions with other RSS sources
            if not update.external_id.startswith("eurlex-"):
                update.external_id = f"eurlex-{update.external_id}"

        logger.info("Fetched %d entries from EUR-Lex feed", len(updates))
        return updates
