from datetime import datetime

from pydantic import BaseModel

from rcm_app.schemas.common import DisplayMode, TrafficLight


class ImpactAssessmentBase(BaseModel):
    relevance_score: int
    urgency_score: int
    compliance_effort_score: int
    business_impact_score: int
    aggregate_relevance: float
    aggregate_impact: float
    traffic_light: TrafficLight
    classification_method: str
    explanation: str
    recommended_actions: list[str] | None = None
    affected_departments: list[str] | None = None


class ImpactAssessmentResponse(ImpactAssessmentBase):
    id: int
    update_id: int
    profile_id: int
    assessed_at: datetime

    model_config = {"from_attributes": True}


class AssessmentGenerateRequest(BaseModel):
    update_id: int
    profile_id: int


class AssessmentBatchRequest(BaseModel):
    profile_id: int


class AssessmentSummary(BaseModel):
    total: int
    high: int
    medium: int
    low: int
    by_jurisdiction: dict[str, int]


class SimpleDisplayScore(BaseModel):
    """Simple 1-5 display mode."""
    relevance: int
    impact: int
    explanation: str


class TrafficLightDisplay(BaseModel):
    """Traffic light display mode."""
    level: TrafficLight
    label: str


class AssessmentDisplayResponse(BaseModel):
    """Assessment with display-mode-specific formatting."""
    assessment: ImpactAssessmentResponse
    display_mode: DisplayMode
    simple: SimpleDisplayScore | None = None
    traffic_light_display: TrafficLightDisplay | None = None
