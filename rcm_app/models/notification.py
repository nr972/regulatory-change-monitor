from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from rcm_app.database import Base


class NotificationConfig(Base):
    __tablename__ = "notification_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel_type: Mapped[str] = mapped_column(String(20), nullable=False)  # email, slack
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    min_relevance_score: Mapped[int] = mapped_column(Integer, default=3)
    profile_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("company_profiles.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    config_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("notification_configs.id"), nullable=False
    )
    assessment_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("impact_assessments.id"), nullable=True
    )
    sent_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    channel_type: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
