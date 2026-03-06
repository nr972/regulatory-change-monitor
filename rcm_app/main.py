import logging
import os
import signal
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI

from rcm_app.config import settings
from rcm_app.database import Base, SessionLocal, engine
from rcm_app.routers import assessments, fetch, notifications, profiles, scheduler, sources, updates
from rcm_app.seed import seed_profiles, seed_sample_updates, seed_sources

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables and seed data
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")

    db = SessionLocal()
    try:
        seed_sources(db)
        seed_profiles(db)
        seed_sample_updates(db)
    finally:
        db.close()

    # Optionally start scheduler
    if settings.scheduler_enabled:
        from rcm_app.services.scheduler import start_scheduler
        start_scheduler()

    yield

    # Shutdown
    from rcm_app.services.scheduler import stop_scheduler
    stop_scheduler()
    logger.info("Shutting down")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# Mount routers
app.include_router(sources.router, prefix=settings.api_prefix)
app.include_router(updates.router, prefix=settings.api_prefix)
app.include_router(fetch.router, prefix=settings.api_prefix)
app.include_router(profiles.router, prefix=settings.api_prefix)
app.include_router(assessments.router, prefix=settings.api_prefix)
app.include_router(notifications.router, prefix=settings.api_prefix)
app.include_router(scheduler.router, prefix=settings.api_prefix)


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "healthy", "app": settings.app_name}


@app.post("/api/shutdown")
def shutdown() -> dict:
    """Gracefully shut down the application.

    Sends SIGTERM to the process group after a short delay so the HTTP
    response is returned first. The startup script's trap handles cleanup
    of all child processes.
    """

    def _deferred_kill():
        try:
            # Send SIGTERM to the entire process group so start.sh's trap fires
            os.killpg(os.getpgid(os.getpid()), signal.SIGTERM)
        except OSError:
            # Fallback: kill just this process
            os.kill(os.getpid(), signal.SIGTERM)

    # Delay slightly so the JSON response reaches the caller
    threading.Timer(0.5, _deferred_kill).start()
    return {"status": "shutting_down"}
