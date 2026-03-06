from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.schemas.regulatory_update import (
    RegulatoryUpdateDetail,
    RegulatoryUpdateListResponse,
    RegulatoryUpdateResponse,
)

router = APIRouter(prefix="/updates", tags=["updates"])


@router.get("", response_model=RegulatoryUpdateListResponse)
def list_updates(
    jurisdiction: str | None = None,
    source_id: int | None = None,
    document_type: str | None = None,
    search: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> dict:
    query = select(RegulatoryUpdate)

    if jurisdiction:
        query = query.where(RegulatoryUpdate.jurisdiction == jurisdiction)
    if source_id:
        query = query.where(RegulatoryUpdate.source_id == source_id)
    if document_type:
        query = query.where(RegulatoryUpdate.document_type == document_type)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            RegulatoryUpdate.title.ilike(pattern) | RegulatoryUpdate.summary.ilike(pattern)
        )
    if date_from:
        query = query.where(RegulatoryUpdate.published_at >= date_from)
    if date_to:
        query = query.where(RegulatoryUpdate.published_at <= date_to)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    # Paginate
    query = query.order_by(RegulatoryUpdate.published_at.desc().nulls_last())
    query = query.offset((page - 1) * page_size).limit(page_size)
    items = list(db.scalars(query).all())

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{update_id}", response_model=RegulatoryUpdateDetail)
def get_update(update_id: int, db: Session = Depends(get_db)) -> RegulatoryUpdate:
    update = db.get(RegulatoryUpdate, update_id)
    if not update:
        raise HTTPException(status_code=404, detail="Update not found")
    return update
