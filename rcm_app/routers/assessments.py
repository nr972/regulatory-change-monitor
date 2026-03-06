from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from rcm_app.database import get_db
from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.impact_assessment import ImpactAssessment
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.schemas.common import DisplayMode
from rcm_app.schemas.impact_assessment import (
    AssessmentBatchRequest,
    AssessmentDisplayResponse,
    AssessmentGenerateRequest,
    AssessmentSummary,
    ImpactAssessmentResponse,
)
from rcm_app.services.assessor import assess_update
from rcm_app.services.scorer import format_for_display

router = APIRouter(prefix="/assessments", tags=["assessments"])


@router.get("", response_model=list[ImpactAssessmentResponse])
def list_assessments(
    profile_id: int | None = None,
    traffic_light: str | None = None,
    min_relevance: int | None = None,
    display_mode: DisplayMode = DisplayMode.multi_dimensional,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ImpactAssessment]:
    query = select(ImpactAssessment)
    if profile_id:
        query = query.where(ImpactAssessment.profile_id == profile_id)
    if traffic_light:
        query = query.where(ImpactAssessment.traffic_light == traffic_light)
    if min_relevance:
        query = query.where(ImpactAssessment.relevance_score >= min_relevance)
    query = query.order_by(ImpactAssessment.aggregate_impact.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    return list(db.scalars(query).all())


@router.get("/summary", response_model=AssessmentSummary)
def get_assessment_summary(
    profile_id: int | None = None,
    db: Session = Depends(get_db),
) -> dict:
    base = select(ImpactAssessment)
    if profile_id:
        base = base.where(ImpactAssessment.profile_id == profile_id)

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    high = db.scalar(
        select(func.count()).select_from(
            base.where(ImpactAssessment.traffic_light == "high").subquery()
        )
    ) or 0
    medium = db.scalar(
        select(func.count()).select_from(
            base.where(ImpactAssessment.traffic_light == "medium").subquery()
        )
    ) or 0
    low = db.scalar(
        select(func.count()).select_from(
            base.where(ImpactAssessment.traffic_light == "low").subquery()
        )
    ) or 0

    # By jurisdiction via the related update
    jurisdiction_query = (
        select(
            RegulatoryUpdate.jurisdiction,
            func.count(ImpactAssessment.id),
        )
        .join(RegulatoryUpdate, ImpactAssessment.update_id == RegulatoryUpdate.id)
    )
    if profile_id:
        jurisdiction_query = jurisdiction_query.where(
            ImpactAssessment.profile_id == profile_id
        )
    jurisdiction_query = jurisdiction_query.group_by(RegulatoryUpdate.jurisdiction)
    by_jurisdiction = dict(db.execute(jurisdiction_query).all())

    return {
        "total": total,
        "high": high,
        "medium": medium,
        "low": low,
        "by_jurisdiction": by_jurisdiction,
    }


@router.get("/{assessment_id}", response_model=AssessmentDisplayResponse)
def get_assessment(
    assessment_id: int,
    display_mode: DisplayMode = DisplayMode.multi_dimensional,
    db: Session = Depends(get_db),
) -> AssessmentDisplayResponse:
    assessment = db.get(ImpactAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")
    response = ImpactAssessmentResponse.model_validate(assessment)
    return format_for_display(response, display_mode)


@router.post("/generate", response_model=ImpactAssessmentResponse, status_code=201)
def generate_assessment(
    data: AssessmentGenerateRequest, db: Session = Depends(get_db)
) -> ImpactAssessment:
    update = db.get(RegulatoryUpdate, data.update_id)
    if not update:
        raise HTTPException(status_code=404, detail="Update not found")
    profile = db.get(CompanyProfile, data.profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Check if assessment already exists
    existing = db.scalar(
        select(ImpactAssessment).where(
            ImpactAssessment.update_id == data.update_id,
            ImpactAssessment.profile_id == data.profile_id,
        )
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Assessment already exists for this update and profile",
        )

    return assess_update(db, update, profile)


@router.post("/batch", response_model=list[ImpactAssessmentResponse])
def batch_assess(
    data: AssessmentBatchRequest, db: Session = Depends(get_db)
) -> list[ImpactAssessment]:
    profile = db.get(CompanyProfile, data.profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    # Find updates that don't have assessments for this profile
    assessed_ids = select(ImpactAssessment.update_id).where(
        ImpactAssessment.profile_id == data.profile_id
    )
    unassessed = db.scalars(
        select(RegulatoryUpdate).where(RegulatoryUpdate.id.not_in(assessed_ids))
    ).all()

    results = []
    for update in unassessed:
        assessment = assess_update(db, update, profile)
        results.append(assessment)

    return results
