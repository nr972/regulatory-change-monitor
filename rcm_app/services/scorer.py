"""Score aggregation and display mode conversion.

Multi-dimensional scores are always stored in the database. This module
computes aggregate values and converts to different display modes.
"""

from rcm_app.schemas.common import DisplayMode, TrafficLight
from rcm_app.schemas.impact_assessment import (
    AssessmentDisplayResponse,
    ImpactAssessmentResponse,
    SimpleDisplayScore,
    TrafficLightDisplay,
)


def compute_aggregate_relevance(relevance_score: int) -> float:
    """Aggregate relevance is the relevance score itself."""
    return float(relevance_score)


def compute_aggregate_impact(
    urgency_score: int,
    compliance_effort_score: int,
    business_impact_score: int,
) -> float:
    """Weighted average of impact dimensions."""
    return round(
        (urgency_score * 0.3 + compliance_effort_score * 0.3 + business_impact_score * 0.4),
        2,
    )


def compute_traffic_light(aggregate_impact: float) -> TrafficLight:
    """Map aggregate impact to traffic light."""
    if aggregate_impact >= 3.5:
        return TrafficLight.high
    elif aggregate_impact >= 2.0:
        return TrafficLight.medium
    else:
        return TrafficLight.low


TRAFFIC_LIGHT_LABELS = {
    TrafficLight.high: "High Impact - Immediate attention required",
    TrafficLight.medium: "Medium Impact - Review recommended",
    TrafficLight.low: "Low Impact - Monitor only",
}


def format_for_display(
    assessment: ImpactAssessmentResponse,
    display_mode: DisplayMode,
) -> AssessmentDisplayResponse:
    """Format an assessment for a specific display mode."""
    result = AssessmentDisplayResponse(
        assessment=assessment,
        display_mode=display_mode,
    )

    if display_mode == DisplayMode.simple:
        result.simple = SimpleDisplayScore(
            relevance=round(assessment.aggregate_relevance),
            impact=round(assessment.aggregate_impact),
            explanation=assessment.explanation,
        )
    elif display_mode == DisplayMode.traffic_light:
        tl = TrafficLight(assessment.traffic_light)
        result.traffic_light_display = TrafficLightDisplay(
            level=tl,
            label=TRAFFIC_LIGHT_LABELS[tl],
        )

    return result
