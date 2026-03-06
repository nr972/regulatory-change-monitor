import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.models.fetch_run import FetchRun
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.models.source import Source
from rcm_app.scrapers import get_scraper
from rcm_app.scrapers.base import RawUpdate

logger = logging.getLogger(__name__)


async def run_fetch(db: Session, source_id: int | None = None) -> FetchRun:
    """Run a fetch for one or all enabled sources.

    Args:
        db: Database session.
        source_id: If provided, fetch only this source. Otherwise fetch all enabled sources.

    Returns:
        The FetchRun record with results.
    """
    fetch_run = FetchRun(
        source_id=source_id,
        status="running",
        started_at=datetime.now(timezone.utc),
    )
    db.add(fetch_run)
    db.commit()
    db.refresh(fetch_run)

    try:
        query = select(Source).where(Source.enabled.is_(True))
        if source_id is not None:
            query = query.where(Source.id == source_id)
        sources = list(db.scalars(query).all())

        if not sources:
            fetch_run.status = "completed"
            fetch_run.completed_at = datetime.now(timezone.utc)
            db.commit()
            return fetch_run

        total_found = 0
        total_new = 0

        for source in sources:
            found, new = await _fetch_source(db, source)
            total_found += found
            total_new += new

        fetch_run.updates_found = total_found
        fetch_run.updates_new = total_new
        fetch_run.status = "completed"
        fetch_run.completed_at = datetime.now(timezone.utc)

    except Exception as e:
        logger.exception("Fetch run failed")
        fetch_run.status = "failed"
        fetch_run.error_message = str(e)[:2000]
        fetch_run.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(fetch_run)
    return fetch_run


async def _fetch_source(db: Session, source: Source) -> tuple[int, int]:
    """Fetch updates from a single source. Returns (found, new) counts."""
    try:
        scraper = get_scraper(source.scraper_key)
        raw_updates = await scraper.fetch(source.url, source.config_json)
    except Exception:
        logger.exception("Scraper failed for source %s (id=%d)", source.name, source.id)
        return 0, 0

    found = len(raw_updates)
    new = 0

    for raw in raw_updates:
        existing = db.scalar(
            select(RegulatoryUpdate).where(RegulatoryUpdate.external_id == raw.external_id)
        )
        if existing:
            continue

        update = RegulatoryUpdate(
            source_id=source.id,
            external_id=raw.external_id,
            title=raw.title,
            summary=raw.summary,
            full_text=raw.full_text,
            url=raw.url,
            jurisdiction=source.jurisdiction,
            regulatory_body=raw.regulatory_body,
            document_type=raw.document_type,
            topics=raw.topics if raw.topics else None,
            published_at=raw.published_at,
            fetched_at=datetime.now(timezone.utc),
        )
        db.add(update)
        new += 1

    source.last_fetched_at = datetime.now(timezone.utc)
    db.commit()

    logger.info(
        "Source '%s': found %d updates, %d new", source.name, found, new
    )
    return found, new
