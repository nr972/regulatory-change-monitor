from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

import bleach


@dataclass
class RawUpdate:
    """Standardized output from any scraper."""
    external_id: str
    title: str
    url: str
    summary: str | None = None
    full_text: str | None = None
    published_at: datetime | None = None
    regulatory_body: str | None = None
    document_type: str | None = None
    topics: list[str] = field(default_factory=list)


# Allowed HTML tags for sanitized content
ALLOWED_TAGS = [
    "p", "br", "b", "i", "em", "strong", "ul", "ol", "li",
    "h1", "h2", "h3", "h4", "h5", "h6", "a", "blockquote",
]
ALLOWED_ATTRIBUTES = {"a": ["href", "title"]}


class BaseScraper(ABC):
    """Abstract base class for all regulatory source scrapers."""

    @abstractmethod
    async def fetch(self, url: str, config: dict | None = None) -> list[RawUpdate]:
        """Fetch regulatory updates from a source.

        Args:
            url: The source URL to fetch from.
            config: Optional source-specific configuration.

        Returns:
            List of parsed regulatory updates.
        """

    @staticmethod
    def sanitize_html(raw_html: str) -> str:
        """Strip dangerous HTML tags, keeping safe formatting."""
        return bleach.clean(
            raw_html,
            tags=ALLOWED_TAGS,
            attributes=ALLOWED_ATTRIBUTES,
            strip=True,
        )
