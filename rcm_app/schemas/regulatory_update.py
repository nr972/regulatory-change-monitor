from datetime import datetime

from pydantic import BaseModel

from rcm_app.schemas.common import Jurisdiction


class RegulatoryUpdateResponse(BaseModel):
    id: int
    source_id: int
    external_id: str
    title: str
    summary: str | None = None
    url: str
    jurisdiction: str
    regulatory_body: str | None = None
    document_type: str | None = None
    topics: list[str] | None = None
    published_at: datetime | None = None
    fetched_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class RegulatoryUpdateDetail(RegulatoryUpdateResponse):
    full_text: str | None = None


class RegulatoryUpdateListResponse(BaseModel):
    items: list[RegulatoryUpdateResponse]
    total: int
    page: int
    page_size: int


class RegulatoryUpdateFilters(BaseModel):
    jurisdiction: Jurisdiction | None = None
    source_id: int | None = None
    document_type: str | None = None
    search: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = 1
    page_size: int = 20
