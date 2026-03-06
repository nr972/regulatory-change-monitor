import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.fetch_run import FetchRun
from rcm_app.schemas.fetch import FetchRequest, FetchRunResponse
from rcm_app.services.fetcher import run_fetch

router = APIRouter(prefix="/fetch", tags=["fetch"])


@router.post("", response_model=FetchRunResponse)
async def trigger_fetch(
    data: FetchRequest | None = None, db: Session = Depends(get_db)
) -> FetchRun:
    source_id = data.source_id if data else None
    result = await run_fetch(db, source_id=source_id)
    return result


@router.get("/runs", response_model=list[FetchRunResponse])
def list_fetch_runs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[FetchRun]:
    query = select(FetchRun).order_by(FetchRun.started_at.desc()).limit(limit)
    return list(db.scalars(query).all())


@router.get("/runs/{run_id}", response_model=FetchRunResponse)
def get_fetch_run(run_id: int, db: Session = Depends(get_db)) -> FetchRun:
    run = db.get(FetchRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Fetch run not found")
    return run
