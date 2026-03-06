from fastapi import APIRouter
from pydantic import BaseModel

from rcm_app.services.scheduler import (
    get_status,
    start_scheduler,
    stop_scheduler,
    update_interval,
)

router = APIRouter(prefix="/scheduler", tags=["scheduler"])


class IntervalUpdate(BaseModel):
    minutes: int


@router.get("/status")
def scheduler_status() -> dict:
    return get_status()


@router.post("/start")
def scheduler_start() -> dict:
    start_scheduler()
    return get_status()


@router.post("/stop")
def scheduler_stop() -> dict:
    stop_scheduler()
    return get_status()


@router.put("/interval")
def scheduler_update_interval(data: IntervalUpdate) -> dict:
    if data.minutes < 1:
        return {"error": "Interval must be at least 1 minute"}
    update_interval(data.minutes)
    return get_status()
