from datetime import datetime

from pydantic import BaseModel, HttpUrl, field_validator

from rcm_app.schemas.common import Jurisdiction, SourceType


class SourceBase(BaseModel):
    name: str
    source_type: SourceType
    url: str
    jurisdiction: Jurisdiction
    scraper_key: str
    config_json: dict | None = None
    enabled: bool = True
    fetch_interval_minutes: int = 360

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        HttpUrl(v)
        return v


class SourceCreate(SourceBase):
    pass


class SourceUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    config_json: dict | None = None
    enabled: bool | None = None
    fetch_interval_minutes: int | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str | None) -> str | None:
        if v is not None:
            HttpUrl(v)
        return v


class SourceResponse(SourceBase):
    id: int
    last_fetched_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
