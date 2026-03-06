import logging
from datetime import datetime, timezone
from time import mktime

import feedparser
import httpx

from rcm_app.config import settings
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)


class RssScraper(BaseScraper):
    """Generic RSS/Atom feed scraper using feedparser."""

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        headers = {"User-Agent": settings.scrape_user_agent}
        async with httpx.AsyncClient(timeout=settings.scrape_timeout_seconds) as client:
            response = await client.get(url, headers=headers, follow_redirects=True)
            response.raise_for_status()

        feed = feedparser.parse(response.text)

        if feed.bozo and not feed.entries:
            logger.warning("Failed to parse RSS feed from %s: %s", url, feed.bozo_exception)
            return []

        updates: list[RawUpdate] = []
        for entry in feed.entries:
            external_id = entry.get("id") or entry.get("link", "")
            if not external_id:
                continue

            title = entry.get("title", "Untitled")
            link = entry.get("link", url)
            summary = self.sanitize_html(entry.get("summary", "")) if entry.get("summary") else None
            full_text = None
            if entry.get("content"):
                full_text = self.sanitize_html(entry.content[0].get("value", ""))

            published_at = None
            if entry.get("published_parsed"):
                published_at = datetime.fromtimestamp(
                    mktime(entry.published_parsed), tz=timezone.utc
                )
            elif entry.get("updated_parsed"):
                published_at = datetime.fromtimestamp(
                    mktime(entry.updated_parsed), tz=timezone.utc
                )

            updates.append(
                RawUpdate(
                    external_id=external_id,
                    title=title,
                    url=link,
                    summary=summary,
                    full_text=full_text,
                    published_at=published_at,
                    topics=_extract_tags(entry),
                )
            )

        logger.info("Parsed %d entries from RSS feed %s", len(updates), url)
        return updates


def _extract_tags(entry) -> list[str]:
    """Extract category/tag labels from a feed entry."""
    tags = entry.get("tags", [])
    return [tag.get("term", "") for tag in tags if tag.get("term")]
