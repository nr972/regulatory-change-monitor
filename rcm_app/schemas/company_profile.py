from datetime import datetime

from pydantic import BaseModel


class CompanyProfileBase(BaseModel):
    name: str
    description: str | None = None
    industries: list[str] = []
    jurisdictions: list[str] = []
    data_types_processed: list[str] = []
    ai_systems: list[str] = []
    business_activities: list[str] = []
    compliance_frameworks: list[str] = []
    keywords: list[str] = []


class CompanyProfileCreate(CompanyProfileBase):
    is_default: bool = False


class CompanyProfileUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    industries: list[str] | None = None
    jurisdictions: list[str] | None = None
    data_types_processed: list[str] | None = None
    ai_systems: list[str] | None = None
    business_activities: list[str] | None = None
    compliance_frameworks: list[str] | None = None
    keywords: list[str] | None = None


class CompanyProfileResponse(CompanyProfileBase):
    id: int
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
