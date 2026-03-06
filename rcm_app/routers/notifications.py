from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.notification import NotificationConfig, NotificationLog
from rcm_app.schemas.notification import (
    NotificationConfigCreate,
    NotificationConfigResponse,
    NotificationConfigUpdate,
    NotificationLogResponse,
)
from rcm_app.services.notifier import send_email, send_slack

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/configs", response_model=list[NotificationConfigResponse])
def list_configs(db: Session = Depends(get_db)) -> list[NotificationConfig]:
    return list(db.scalars(select(NotificationConfig)).all())


@router.post("/configs", response_model=NotificationConfigResponse, status_code=201)
def create_config(
    data: NotificationConfigCreate, db: Session = Depends(get_db)
) -> NotificationConfig:
    if data.channel_type not in ("email", "slack"):
        raise HTTPException(status_code=422, detail="channel_type must be 'email' or 'slack'")
    config = NotificationConfig(**data.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.put("/configs/{config_id}", response_model=NotificationConfigResponse)
def update_config(
    config_id: int, data: NotificationConfigUpdate, db: Session = Depends(get_db)
) -> NotificationConfig:
    config = db.get(NotificationConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(config, field, value)
    db.commit()
    db.refresh(config)
    return config


@router.delete("/configs/{config_id}", status_code=204)
def delete_config(config_id: int, db: Session = Depends(get_db)) -> None:
    config = db.get(NotificationConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    db.delete(config)
    db.commit()


@router.post("/test/{config_id}")
async def test_notification(
    config_id: int, db: Session = Depends(get_db)
) -> dict:
    config = db.get(NotificationConfig, config_id)
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")

    try:
        if config.channel_type == "email":
            await send_email(
                config.config_json,
                "Regulatory Monitor — Test Notification",
                "<h2>Test Notification</h2><p>This is a test notification from the Regulatory Change Monitor.</p>",
            )
        elif config.channel_type == "slack":
            await send_slack(
                config.config_json,
                "*Regulatory Change Monitor* — Test notification :white_check_mark:",
            )
        return {"status": "sent", "channel": config.channel_type}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send: {e}")


@router.get("/logs", response_model=list[NotificationLogResponse])
def list_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[NotificationLog]:
    query = select(NotificationLog).order_by(NotificationLog.sent_at.desc()).limit(limit)
    return list(db.scalars(query).all())
