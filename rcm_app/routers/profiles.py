from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.company_profile import CompanyProfile
from rcm_app.schemas.company_profile import (
    CompanyProfileCreate,
    CompanyProfileResponse,
    CompanyProfileUpdate,
)

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("", response_model=list[CompanyProfileResponse])
def list_profiles(db: Session = Depends(get_db)) -> list[CompanyProfile]:
    query = select(CompanyProfile).order_by(CompanyProfile.is_default.desc(), CompanyProfile.name)
    return list(db.scalars(query).all())


@router.post("", response_model=CompanyProfileResponse, status_code=201)
def create_profile(
    data: CompanyProfileCreate, db: Session = Depends(get_db)
) -> CompanyProfile:
    # If this is set as default, unset any existing default
    if data.is_default:
        _unset_defaults(db)

    profile = CompanyProfile(**data.model_dump())
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/{profile_id}", response_model=CompanyProfileResponse)
def get_profile(profile_id: int, db: Session = Depends(get_db)) -> CompanyProfile:
    profile = db.get(CompanyProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.put("/{profile_id}", response_model=CompanyProfileResponse)
def update_profile(
    profile_id: int, data: CompanyProfileUpdate, db: Session = Depends(get_db)
) -> CompanyProfile:
    profile = db.get(CompanyProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile


@router.delete("/{profile_id}", status_code=204)
def delete_profile(profile_id: int, db: Session = Depends(get_db)) -> None:
    profile = db.get(CompanyProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    if profile.is_default:
        raise HTTPException(status_code=400, detail="Cannot delete the default profile")
    db.delete(profile)
    db.commit()


@router.post("/{profile_id}/set-default", response_model=CompanyProfileResponse)
def set_default_profile(
    profile_id: int, db: Session = Depends(get_db)
) -> CompanyProfile:
    profile = db.get(CompanyProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    _unset_defaults(db)
    profile.is_default = True
    db.commit()
    db.refresh(profile)
    return profile


def _unset_defaults(db: Session) -> None:
    """Unset is_default on all profiles."""
    defaults = db.scalars(
        select(CompanyProfile).where(CompanyProfile.is_default.is_(True))
    ).all()
    for p in defaults:
        p.is_default = False
