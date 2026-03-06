"""Generic web page scraper using BeautifulSoup4.

Config-driven scraper for extracting regulatory updates from HTML pages.
CSS selectors are provided via the source's config_json field.
"""

import logging
from datetime import datetime
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from rcm_app.config import settings
from rcm_app.scrapers.base import BaseScraper, RawUpdate

logger = logging.getLogger(__name__)


class WebGenericScraper(BaseScraper):
    """Config-driven web scraper for arbitrary regulatory pages.

    Expects config_json with CSS selectors:
    {
        "article_selector": ".news-item",        # selector for each article container
        "title_selector": "h2 a",                # title element within article
        "link_selector": "h2 a",                 # link element (href attribute)
        "summary_selector": ".summary",           # optional summary text
        "date_selector": ".date",                 # optional date element
        "date_format": "%B %d, %Y",              # strptime format for dates
    }
    """

    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        if not config:
            logger.warning("WebGenericScraper requires config_json with CSS selectors")
            return []

        article_selector = config.get("article_selector")
        if not article_selector:
            logger.warning("Missing 'article_selector' in config for %s", url)
            return []

        headers = {"User-Agent": settings.scrape_user_agent}
        async with httpx.AsyncClient(timeout=settings.scrape_timeout_seconds) as client:
            response = await client.get(url, headers=headers, follow_redirects=True)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        articles = soup.select(article_selector)

        title_sel = config.get("title_selector", "h2 a")
        link_sel = config.get("link_selector", "h2 a")
        summary_sel = config.get("summary_selector")
        date_sel = config.get("date_selector")
        date_fmt = config.get("date_format", "%B %d, %Y")

        updates: list[RawUpdate] = []

        for article in articles:
            title_el = article.select_one(title_sel)
            if not title_el:
                continue

            title = title_el.get_text(strip=True)
            if not title:
                continue

            link_el = article.select_one(link_sel)
            link = ""
            if link_el:
                href = link_el.get("href", "")
                link = urljoin(url, href) if href else ""

            external_id = link or f"web-{url}-{title[:100]}"

            summary = None
            if summary_sel:
                summary_el = article.select_one(summary_sel)
                if summary_el:
                    summary = self.sanitize_html(summary_el.get_text(strip=True))

            published_at = None
            if date_sel:
                date_el = article.select_one(date_sel)
                if date_el:
                    try:
                        published_at = datetime.strptime(
                            date_el.get_text(strip=True), date_fmt
                        )
                    except ValueError:
                        pass

            updates.append(
                RawUpdate(
                    external_id=external_id,
                    title=title,
                    url=link,
                    summary=summary,
                    published_at=published_at,
                )
            )

        logger.info("Scraped %d articles from %s", len(updates), url)
        return updates
