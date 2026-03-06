from rcm_app.schemas.common import DisplayMode, TrafficLight
from rcm_app.schemas.impact_assessment import ImpactAssessmentResponse
from rcm_app.services.scorer import (
    compute_aggregate_impact,
    compute_aggregate_relevance,
    compute_traffic_light,
    format_for_display,
)
from datetime import datetime


def test_aggregate_relevance():
    assert compute_aggregate_relevance(4) == 4.0
    assert compute_aggregate_relevance(1) == 1.0


def test_aggregate_impact():
    # urgency=4 (0.3), effort=3 (0.3), business=5 (0.4)
    result = compute_aggregate_impact(4, 3, 5)
    expected = 4 * 0.3 + 3 * 0.3 + 5 * 0.4  # 1.2 + 0.9 + 2.0 = 4.1
    assert result == expected


def test_traffic_light_high():
    assert compute_traffic_light(4.0) == TrafficLight.high
    assert compute_traffic_light(3.5) == TrafficLight.high


def test_traffic_light_medium():
    assert compute_traffic_light(3.0) == TrafficLight.medium
    assert compute_traffic_light(2.0) == TrafficLight.medium


def test_traffic_light_low():
    assert compute_traffic_light(1.5) == TrafficLight.low
    assert compute_traffic_light(1.0) == TrafficLight.low


def _make_assessment_response() -> ImpactAssessmentResponse:
    return ImpactAssessmentResponse(
        id=1,
        update_id=1,
        profile_id=1,
        relevance_score=4,
        urgency_score=3,
        compliance_effort_score=3,
        business_impact_score=4,
        aggregate_relevance=4.0,
        aggregate_impact=3.4,
        traffic_light="medium",
        classification_method="keyword",
        explanation="Test explanation",
        recommended_actions=["Review"],
        affected_departments=["legal"],
        assessed_at=datetime(2026, 1, 1),
    )


def test_format_multi_dimensional():
    assessment = _make_assessment_response()
    result = format_for_display(assessment, DisplayMode.multi_dimensional)
    assert result.display_mode == DisplayMode.multi_dimensional
    assert result.simple is None
    assert result.traffic_light_display is None


def test_format_simple():
    assessment = _make_assessment_response()
    result = format_for_display(assessment, DisplayMode.simple)
    assert result.simple is not None
    assert result.simple.relevance == 4
    assert result.simple.impact == 3


def test_format_traffic_light():
    assessment = _make_assessment_response()
    result = format_for_display(assessment, DisplayMode.traffic_light)
    assert result.traffic_light_display is not None
    assert result.traffic_light_display.level == TrafficLight.medium
    assert "Medium Impact" in result.traffic_light_display.label
