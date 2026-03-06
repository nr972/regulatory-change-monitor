import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.models.source import Source

logger = logging.getLogger(__name__)

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data" / "sample"


def seed_sources(db: Session) -> None:
    """Seed the database with sources from YAML if the sources table is empty."""
    existing = db.scalar(select(Source.id).limit(1))
    if existing is not None:
        return

    sources_file = SAMPLE_DIR / "sources.yaml"
    if not sources_file.exists():
        logger.warning("No sources.yaml found at %s — skipping seed", sources_file)
        return

    with open(sources_file) as f:
        data = yaml.safe_load(f)

    sources = data.get("sources", [])
    for s in sources:
        source = Source(
            name=s["name"],
            source_type=s["source_type"],
            url=s["url"],
            jurisdiction=s["jurisdiction"],
            scraper_key=s["scraper_key"],
            config_json=s.get("config_json"),
            enabled=s.get("enabled", True),
            fetch_interval_minutes=s.get("fetch_interval_minutes", 360),
        )
        db.add(source)

    db.commit()
    logger.info("Seeded %d sources from %s", len(sources), sources_file)


def seed_profiles(db: Session) -> None:
    """Seed the database with company profiles from YAML if the table is empty."""
    existing = db.scalar(select(CompanyProfile.id).limit(1))
    if existing is not None:
        return

    profiles_file = SAMPLE_DIR / "company_profile.yaml"
    if not profiles_file.exists():
        logger.warning("No company_profile.yaml found at %s — skipping seed", profiles_file)
        return

    with open(profiles_file) as f:
        data = yaml.safe_load(f)

    profiles = data.get("profiles", [])
    for p in profiles:
        profile = CompanyProfile(
            name=p["name"],
            description=p.get("description"),
            is_default=p.get("is_default", False),
            industries=p.get("industries", []),
            jurisdictions=p.get("jurisdictions", []),
            data_types_processed=p.get("data_types_processed", []),
            ai_systems=p.get("ai_systems", []),
            business_activities=p.get("business_activities", []),
            compliance_frameworks=p.get("compliance_frameworks", []),
            keywords=p.get("keywords", []),
        )
        db.add(profile)

    db.commit()
    logger.info("Seeded %d profiles from %s", len(profiles), profiles_file)


def seed_sample_updates(db: Session) -> None:
    """Seed sample regulatory updates and auto-assess against default profile."""
    existing = db.scalar(select(RegulatoryUpdate.id).limit(1))
    if existing is not None:
        return

    updates_file = SAMPLE_DIR / "sample_updates.json"
    if not updates_file.exists():
        logger.warning("No sample_updates.json found — skipping seed")
        return

    # We need at least one source to attach updates to
    first_source = db.scalar(select(Source).limit(1))
    if first_source is None:
        logger.warning("No sources in DB — skipping sample updates seed")
        return

    with open(updates_file) as f:
        updates_data = json.load(f)

    for u in updates_data:
        published_at = None
        if u.get("published_at"):
            try:
                published_at = datetime.fromisoformat(u["published_at"].replace("Z", "+00:00"))
            except ValueError:
                pass

        update = RegulatoryUpdate(
            source_id=first_source.id,
            external_id=u["external_id"],
            title=u["title"],
            summary=u.get("summary"),
            full_text=u.get("full_text"),
            url=u["url"],
            jurisdiction=u["jurisdiction"],
            regulatory_body=u.get("regulatory_body"),
            document_type=u.get("document_type"),
            topics=u.get("topics"),
            published_at=published_at,
            fetched_at=datetime.now(timezone.utc),
        )
        db.add(update)

    db.commit()
    logger.info("Seeded %d sample updates", len(updates_data))

    # Auto-assess against default profile
    default_profile = db.scalar(
        select(CompanyProfile).where(CompanyProfile.is_default.is_(True))
    )
    if default_profile:
        from rcm_app.services.assessor import assess_update

        all_updates = db.scalars(select(RegulatoryUpdate)).all()
        count = 0
        for update in all_updates:
            assess_update(db, update, default_profile)
            count += 1
        logger.info("Auto-assessed %d sample updates against '%s'", count, default_profile.name)
