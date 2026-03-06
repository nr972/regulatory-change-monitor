"""Background scheduler for periodic fetch and assessment runs."""

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.config import settings
from rcm_app.database import SessionLocal
from rcm_app.models.company_profile import CompanyProfile
from rcm_app.services.assessor import assess_update
from rcm_app.services.fetcher import run_fetch
from rcm_app.services.notifier import notify_new_assessments

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None

JOB_ID = "regulatory_monitor_fetch"


async def _scheduled_run() -> None:
    """Run a full fetch, assess, and notify cycle."""
    logger.info("Scheduled run starting")
    db = SessionLocal()
    try:
        # 1. Fetch from all sources
        fetch_run = await run_fetch(db, source_id=None)
        logger.info(
            "Fetch complete: %d found, %d new",
            fetch_run.updates_found,
            fetch_run.updates_new,
        )

        # 2. Assess new updates against default profile
        if fetch_run.updates_new > 0:
            default_profile = db.scalar(
                select(CompanyProfile).where(CompanyProfile.is_default.is_(True))
            )
            if default_profile:
                from rcm_app.models.impact_assessment import ImpactAssessment
                from rcm_app.models.regulatory_update import RegulatoryUpdate

                assessed_ids = select(ImpactAssessment.update_id).where(
                    ImpactAssessment.profile_id == default_profile.id
                )
                unassessed = db.scalars(
                    select(RegulatoryUpdate).where(
                        RegulatoryUpdate.id.not_in(assessed_ids)
                    )
                ).all()

                new_assessments = []
                for update in unassessed:
                    assessment = assess_update(db, update, default_profile)
                    new_assessments.append(assessment)

                # 3. Send notifications
                if new_assessments:
                    sent = await notify_new_assessments(db, new_assessments)
                    logger.info(
                        "Assessed %d updates, sent %d notifications",
                        len(new_assessments),
                        sent,
                    )
    except Exception:
        logger.exception("Scheduled run failed")
    finally:
        db.close()


def get_scheduler() -> AsyncIOScheduler | None:
    return _scheduler


def start_scheduler(interval_minutes: int | None = None) -> AsyncIOScheduler:
    """Start the background scheduler."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        logger.info("Scheduler already running")
        return _scheduler

    interval = interval_minutes or settings.scheduler_interval_minutes
    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        _scheduled_run,
        trigger=IntervalTrigger(minutes=interval),
        id=JOB_ID,
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started with interval=%d minutes", interval)
    return _scheduler


def stop_scheduler() -> None:
    """Stop the background scheduler."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
    _scheduler = None


def update_interval(minutes: int) -> None:
    """Update the scheduler interval."""
    global _scheduler
    if _scheduler is None or not _scheduler.running:
        start_scheduler(minutes)
        return

    _scheduler.reschedule_job(
        JOB_ID,
        trigger=IntervalTrigger(minutes=minutes),
    )
    logger.info("Scheduler interval updated to %d minutes", minutes)


def get_status() -> dict:
    """Get current scheduler status."""
    if _scheduler is None or not _scheduler.running:
        return {"running": False, "next_run": None, "interval_minutes": None}

    job = _scheduler.get_job(JOB_ID)
    next_run = None
    if job and job.next_run_time:
        next_run = job.next_run_time.isoformat()

    return {
        "running": True,
        "next_run": next_run,
        "interval_minutes": settings.scheduler_interval_minutes,
    }
