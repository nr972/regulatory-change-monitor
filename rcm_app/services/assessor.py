"""Impact assessment generation — rule-based and LLM-powered.

Rule-based mode works without an API key. LLM mode provides richer
assessments when an Anthropic API key is configured.
"""

import json
import logging
from datetime import datetime, timezone

import anthropic
from sqlalchemy.orm import Session

from rcm_app.config import settings
from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.impact_assessment import ImpactAssessment
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.services.classifier import classify_relevance_keyword
from rcm_app.services.scorer import (
    compute_aggregate_impact,
    compute_aggregate_relevance,
    compute_traffic_light,
)

logger = logging.getLogger(__name__)

# Document types that suggest higher urgency
HIGH_URGENCY_TYPES = {"final_rule", "enforcement_action", "emergency_order", "consent_decree"}
MEDIUM_URGENCY_TYPES = {"proposed_rule", "guidance", "advisory", "directive"}


def assess_update(
    db: Session,
    update: RegulatoryUpdate,
    profile: CompanyProfile,
) -> ImpactAssessment:
    """Generate an impact assessment for an update against a company profile.

    Uses LLM if API key is available, otherwise falls back to rule-based.
    """
    if settings.anthropic_api_key:
        return _assess_llm(db, update, profile)
    return _assess_keyword(db, update, profile)


def _assess_keyword(
    db: Session,
    update: RegulatoryUpdate,
    profile: CompanyProfile,
) -> ImpactAssessment:
    """Rule-based impact assessment using keyword classification."""
    relevance_score = classify_relevance_keyword(update, profile)

    # Urgency based on document type
    doc_type = (update.document_type or "").lower()
    if doc_type in HIGH_URGENCY_TYPES:
        urgency_score = 4
    elif doc_type in MEDIUM_URGENCY_TYPES:
        urgency_score = 3
    else:
        urgency_score = 2

    # Compliance effort heuristic: higher if relevance is high
    compliance_effort_score = min(relevance_score, 4)

    # Business impact: combine relevance and urgency signals
    business_impact_score = min(round((relevance_score + urgency_score) / 2), 5)

    aggregate_relevance = compute_aggregate_relevance(relevance_score)
    aggregate_impact = compute_aggregate_impact(
        urgency_score, compliance_effort_score, business_impact_score
    )
    traffic_light = compute_traffic_light(aggregate_impact)

    explanation = _build_keyword_explanation(
        update, profile, relevance_score, urgency_score
    )
    recommended_actions = _build_keyword_actions(relevance_score, doc_type)
    affected_departments = _infer_departments(update, profile)

    assessment = ImpactAssessment(
        update_id=update.id,
        profile_id=profile.id,
        relevance_score=relevance_score,
        urgency_score=urgency_score,
        compliance_effort_score=compliance_effort_score,
        business_impact_score=business_impact_score,
        aggregate_relevance=aggregate_relevance,
        aggregate_impact=aggregate_impact,
        traffic_light=traffic_light.value,
        classification_method="keyword",
        explanation=explanation,
        recommended_actions=recommended_actions,
        affected_departments=affected_departments,
        assessed_at=datetime.now(timezone.utc),
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


ASSESSMENT_TOOL = {
    "name": "submit_assessment",
    "description": "Submit a structured impact assessment for a regulatory development.",
    "input_schema": {
        "type": "object",
        "properties": {
            "relevance_score": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5,
                "description": "How relevant this development is to the company (1=not relevant, 5=highly relevant)",
            },
            "urgency_score": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5,
                "description": "How urgently the company needs to act (1=no urgency, 5=immediate action needed)",
            },
            "compliance_effort_score": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5,
                "description": "Estimated compliance effort required (1=minimal, 5=major effort)",
            },
            "business_impact_score": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5,
                "description": "Potential business impact (1=negligible, 5=transformative)",
            },
            "explanation": {
                "type": "string",
                "description": "A clear, concise explanation of the assessment rationale (2-4 sentences)",
            },
            "recommended_actions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Specific recommended actions for the company (3-5 items)",
            },
            "affected_departments": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Departments that should be involved (e.g., legal, engineering, compliance)",
            },
        },
        "required": [
            "relevance_score",
            "urgency_score",
            "compliance_effort_score",
            "business_impact_score",
            "explanation",
            "recommended_actions",
            "affected_departments",
        ],
    },
}


def _assess_llm(
    db: Session,
    update: RegulatoryUpdate,
    profile: CompanyProfile,
) -> ImpactAssessment:
    """LLM-powered assessment using Claude with structured tool_use output."""
    try:
        client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

        prompt = _build_llm_prompt(update, profile)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            tools=[ASSESSMENT_TOOL],
            tool_choice={"type": "tool", "name": "submit_assessment"},
            messages=[{"role": "user", "content": prompt}],
        )

        # Extract tool use result
        tool_result = None
        for block in response.content:
            if block.type == "tool_use" and block.name == "submit_assessment":
                tool_result = block.input
                break

        if not tool_result:
            logger.warning("LLM did not return structured assessment, falling back to keyword")
            return _assess_keyword(db, update, profile)

        relevance_score = max(1, min(5, tool_result["relevance_score"]))
        urgency_score = max(1, min(5, tool_result["urgency_score"]))
        compliance_effort_score = max(1, min(5, tool_result["compliance_effort_score"]))
        business_impact_score = max(1, min(5, tool_result["business_impact_score"]))

        aggregate_relevance = compute_aggregate_relevance(relevance_score)
        aggregate_impact = compute_aggregate_impact(
            urgency_score, compliance_effort_score, business_impact_score
        )
        traffic_light = compute_traffic_light(aggregate_impact)

        assessment = ImpactAssessment(
            update_id=update.id,
            profile_id=profile.id,
            relevance_score=relevance_score,
            urgency_score=urgency_score,
            compliance_effort_score=compliance_effort_score,
            business_impact_score=business_impact_score,
            aggregate_relevance=aggregate_relevance,
            aggregate_impact=aggregate_impact,
            traffic_light=traffic_light.value,
            classification_method="llm",
            explanation=tool_result["explanation"],
            recommended_actions=tool_result.get("recommended_actions"),
            affected_departments=tool_result.get("affected_departments"),
            assessed_at=datetime.now(timezone.utc),
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return assessment

    except Exception:
        logger.exception("LLM assessment failed, falling back to keyword")
        return _assess_keyword(db, update, profile)


def _build_llm_prompt(update: RegulatoryUpdate, profile: CompanyProfile) -> str:
    """Build the assessment prompt for Claude."""
    profile_desc = (
        f"Company: {profile.name}\n"
        f"Description: {profile.description or 'N/A'}\n"
        f"Industries: {', '.join(profile.industries or [])}\n"
        f"Operating jurisdictions: {', '.join(profile.jurisdictions or [])}\n"
        f"Data types processed: {', '.join(profile.data_types_processed or [])}\n"
        f"AI systems deployed: {', '.join(profile.ai_systems or [])}\n"
        f"Business activities: {', '.join(profile.business_activities or [])}\n"
        f"Compliance frameworks: {', '.join(profile.compliance_frameworks or [])}\n"
    )

    update_text = update.full_text or update.summary or ""
    update_desc = (
        f"Title: {update.title}\n"
        f"Jurisdiction: {update.jurisdiction}\n"
        f"Regulatory body: {update.regulatory_body or 'Unknown'}\n"
        f"Document type: {update.document_type or 'Unknown'}\n"
        f"Topics: {', '.join(update.topics or [])}\n"
        f"Content:\n{update_text[:3000]}\n"
    )

    return (
        "You are a regulatory compliance analyst. Assess the impact of the following "
        "regulatory development on the company described below.\n\n"
        f"## Company Profile\n{profile_desc}\n"
        f"## Regulatory Development\n{update_desc}\n"
        "Use the submit_assessment tool to provide your structured assessment. "
        "Be specific about why this regulation matters (or doesn't) to this particular company. "
        "Recommended actions should be concrete and actionable."
    )


def _build_keyword_explanation(
    update: RegulatoryUpdate,
    profile: CompanyProfile,
    relevance_score: int,
    urgency_score: int,
) -> str:
    """Generate a template-based explanation for keyword assessments."""
    parts = []

    if relevance_score >= 4:
        parts.append(
            f"This regulatory development is highly relevant to {profile.name}'s operations."
        )
    elif relevance_score >= 3:
        parts.append(
            f"This regulatory development has moderate relevance to {profile.name}'s operations."
        )
    else:
        parts.append(
            f"This regulatory development has limited relevance to {profile.name}'s operations."
        )

    jurisdiction_match = update.jurisdiction in (profile.jurisdictions or [])
    if jurisdiction_match:
        parts.append(
            f"It falls within the {update.jurisdiction} jurisdiction where the company operates."
        )

    doc_type = update.document_type or "regulatory development"
    if urgency_score >= 4:
        parts.append(f"As a {doc_type}, this requires prompt attention and action.")
    elif urgency_score >= 3:
        parts.append(f"As a {doc_type}, this should be reviewed in a timely manner.")

    parts.append(
        "Note: This assessment was generated using keyword matching. "
        "Configure an Anthropic API key for more detailed AI-powered assessments."
    )

    return " ".join(parts)


def _build_keyword_actions(relevance_score: int, doc_type: str) -> list[str]:
    """Generate recommended actions based on score and document type."""
    actions = []

    if relevance_score >= 4:
        actions.append("Review the full text of this regulatory development")
        actions.append("Assess compliance gaps against current policies")
        if doc_type in HIGH_URGENCY_TYPES:
            actions.append("Schedule a compliance team meeting to discuss impact")
            actions.append("Begin developing an implementation timeline")
        elif doc_type in MEDIUM_URGENCY_TYPES:
            actions.append("Consider submitting a public comment if applicable")
            actions.append("Monitor for subsequent developments")
    elif relevance_score >= 3:
        actions.append("Review the summary for potential applicability")
        actions.append("Add to regulatory tracking watchlist")
    else:
        actions.append("No immediate action required — continue monitoring")

    return actions


def _infer_departments(
    update: RegulatoryUpdate,
    profile: CompanyProfile,
) -> list[str]:
    """Infer affected departments from update topics and profile."""
    departments = set()
    text = f"{update.title} {update.summary or ''}".lower()

    topic_department_map = {
        "privacy": ["legal", "compliance", "engineering"],
        "data protection": ["legal", "compliance", "engineering"],
        "cybersecurity": ["security", "engineering", "legal"],
        "ai": ["engineering", "product", "legal", "compliance"],
        "artificial intelligence": ["engineering", "product", "legal", "compliance"],
        "consumer protection": ["legal", "product", "marketing"],
        "incident reporting": ["security", "legal", "compliance"],
        "data broker": ["legal", "compliance", "product"],
        "financial": ["finance", "legal", "compliance"],
    }

    for topic, depts in topic_department_map.items():
        if topic in text:
            departments.update(depts)

    return sorted(departments) if departments else ["legal"]
