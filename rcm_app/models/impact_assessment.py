from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from rcm_app.database import Base


class ImpactAssessment(Base):
    __tablename__ = "impact_assessments"
    __table_args__ = (
        UniqueConstraint("update_id", "profile_id", name="uq_assessment_update_profile"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    update_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("regulatory_updates.id"), nullable=False
    )
    profile_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("company_profiles.id"), nullable=False
    )
    relevance_score: Mapped[int] = mapped_column(Integer, nullable=False)
    urgency_score: Mapped[int] = mapped_column(Integer, nullable=False)
    compliance_effort_score: Mapped[int] = mapped_column(Integer, nullable=False)
    business_impact_score: Mapped[int] = mapped_column(Integer, nullable=False)
    aggregate_relevance: Mapped[float] = mapped_column(Float, nullable=False)
    aggregate_impact: Mapped[float] = mapped_column(Float, nullable=False)
    traffic_light: Mapped[str] = mapped_column(String(10), nullable=False)
    classification_method: Mapped[str] = mapped_column(String(20), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_actions: Mapped[list | None] = mapped_column(JSON, nullable=True)
    affected_departments: Mapped[list | None] = mapped_column(JSON, nullable=True)
    assessed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    update: Mapped["RegulatoryUpdate"] = relationship()  # noqa: F821
    profile: Mapped["CompanyProfile"] = relationship()  # noqa: F821
