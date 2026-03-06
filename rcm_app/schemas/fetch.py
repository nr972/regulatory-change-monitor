from datetime import datetime

from pydantic import BaseModel


class FetchRequest(BaseModel):
    source_id: int | None = None


class FetchRunResponse(BaseModel):
    id: int
    started_at: datetime
    completed_at: datetime | None = None
    source_id: int | None = None
    status: str
    updates_found: int
    updates_new: int
    error_message: str | None = None

    model_config = {"from_attributes": True}
