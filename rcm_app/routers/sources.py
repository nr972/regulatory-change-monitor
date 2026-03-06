from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.source import Source
from rcm_app.schemas.source import SourceCreate, SourceResponse, SourceUpdate

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("", response_model=list[SourceResponse])
def list_sources(
    jurisdiction: str | None = None,
    source_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[Source]:
    query = select(Source)
    if jurisdiction:
        query = query.where(Source.jurisdiction == jurisdiction)
    if source_type:
        query = query.where(Source.source_type == source_type)
    query = query.order_by(Source.created_at.desc())
    return list(db.scalars(query).all())


@router.post("", response_model=SourceResponse, status_code=201)
def create_source(data: SourceCreate, db: Session = Depends(get_db)) -> Source:
    source = Source(**data.model_dump())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.get("/{source_id}", response_model=SourceResponse)
def get_source(source_id: int, db: Session = Depends(get_db)) -> Source:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    return source


@router.put("/{source_id}", response_model=SourceResponse)
def update_source(
    source_id: int, data: SourceUpdate, db: Session = Depends(get_db)
) -> Source:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    db.commit()
    db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: int, db: Session = Depends(get_db)) -> None:
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(source)
    db.commit()
