"""Thin HTTP client for calling the FastAPI backend."""

import os

import httpx

API_URL = os.environ.get("RCM_API_URL", "http://localhost:8000")


def _url(path: str) -> str:
    return f"{API_URL}/api{path}"


def health_check() -> dict:
    return httpx.get(_url("/health"), timeout=5).json()


# Sources
def list_sources(jurisdiction: str | None = None) -> list[dict]:
    params = {}
    if jurisdiction:
        params["jurisdiction"] = jurisdiction
    return httpx.get(_url("/sources"), params=params, timeout=10).json()


def create_source(data: dict) -> dict:
    return httpx.post(_url("/sources"), json=data, timeout=10).json()


def update_source(source_id: int, data: dict) -> dict:
    return httpx.put(_url(f"/sources/{source_id}"), json=data, timeout=10).json()


def delete_source(source_id: int) -> None:
    httpx.delete(_url(f"/sources/{source_id}"), timeout=10)


# Updates
def list_updates(
    page: int = 1,
    page_size: int = 20,
    jurisdiction: str | None = None,
    search: str | None = None,
) -> dict:
    params = {"page": page, "page_size": page_size}
    if jurisdiction:
        params["jurisdiction"] = jurisdiction
    if search:
        params["search"] = search
    return httpx.get(_url("/updates"), params=params, timeout=10).json()


def get_update(update_id: int) -> dict:
    return httpx.get(_url(f"/updates/{update_id}"), timeout=10).json()


# Profiles
def list_profiles() -> list[dict]:
    return httpx.get(_url("/profiles"), timeout=10).json()


def create_profile(data: dict) -> dict:
    return httpx.post(_url("/profiles"), json=data, timeout=10).json()


def update_profile(profile_id: int, data: dict) -> dict:
    return httpx.put(_url(f"/profiles/{profile_id}"), json=data, timeout=10).json()


def delete_profile(profile_id: int) -> None:
    httpx.delete(_url(f"/profiles/{profile_id}"), timeout=10)


def set_default_profile(profile_id: int) -> dict:
    return httpx.post(_url(f"/profiles/{profile_id}/set-default"), timeout=10).json()


# Assessments
def list_assessments(
    profile_id: int | None = None,
    traffic_light: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> list[dict]:
    params = {"page": page, "page_size": page_size}
    if profile_id:
        params["profile_id"] = profile_id
    if traffic_light:
        params["traffic_light"] = traffic_light
    return httpx.get(_url("/assessments"), params=params, timeout=10).json()


def get_assessment(assessment_id: int, display_mode: str = "multi_dimensional") -> dict:
    params = {"display_mode": display_mode}
    return httpx.get(_url(f"/assessments/{assessment_id}"), params=params, timeout=10).json()


def get_assessment_summary(profile_id: int | None = None) -> dict:
    params = {}
    if profile_id:
        params["profile_id"] = profile_id
    return httpx.get(_url("/assessments/summary"), params=params, timeout=10).json()


def generate_assessment(update_id: int, profile_id: int) -> dict:
    return httpx.post(
        _url("/assessments/generate"),
        json={"update_id": update_id, "profile_id": profile_id},
        timeout=30,
    ).json()


def batch_assess(profile_id: int) -> list[dict]:
    return httpx.post(
        _url("/assessments/batch"),
        json={"profile_id": profile_id},
        timeout=120,
    ).json()


# Fetch
def trigger_fetch(source_id: int | None = None) -> dict:
    data = {}
    if source_id:
        data["source_id"] = source_id
    return httpx.post(_url("/fetch"), json=data, timeout=120).json()


def list_fetch_runs(limit: int = 20) -> list[dict]:
    return httpx.get(_url("/fetch/runs"), params={"limit": limit}, timeout=10).json()


# Scheduler
def get_scheduler_status() -> dict:
    return httpx.get(_url("/scheduler/status"), timeout=5).json()


def start_scheduler() -> dict:
    return httpx.post(_url("/scheduler/start"), timeout=5).json()


def stop_scheduler() -> dict:
    return httpx.post(_url("/scheduler/stop"), timeout=5).json()


# Notifications
def list_notification_configs() -> list[dict]:
    return httpx.get(_url("/notifications/configs"), timeout=10).json()


def create_notification_config(data: dict) -> dict:
    return httpx.post(_url("/notifications/configs"), json=data, timeout=10).json()


def test_notification(config_id: int) -> dict:
    return httpx.post(_url(f"/notifications/test/{config_id}"), timeout=30).json()


# Shutdown
def request_shutdown() -> dict:
    return httpx.post(_url("/shutdown"), timeout=5).json()
