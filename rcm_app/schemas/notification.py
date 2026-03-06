from datetime import datetime

from pydantic import BaseModel


class NotificationConfigBase(BaseModel):
    channel_type: str
    enabled: bool = True
    config_json: dict
    min_relevance_score: int = 3
    profile_id: int | None = None


class NotificationConfigCreate(NotificationConfigBase):
    pass


class NotificationConfigUpdate(BaseModel):
    enabled: bool | None = None
    config_json: dict | None = None
    min_relevance_score: int | None = None
    profile_id: int | None = None


class NotificationConfigResponse(NotificationConfigBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationLogResponse(BaseModel):
    id: int
    config_id: int
    assessment_id: int | None = None
    sent_at: datetime
    channel_type: str
    status: str
    error_message: str | None = None

    model_config = {"from_attributes": True}
