from unittest.mock import MagicMock, patch

import pytest

from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.impact_assessment import ImpactAssessment
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.services.assessor import assess_update


@pytest.fixture
def sample_update(db):
    from rcm_app.models.source import Source

    source = Source(
        name="Test Feed",
        source_type="rss",
        url="https://example.com/feed",
        jurisdiction="us_federal",
        scraper_key="rss",
    )
    db.add(source)
    db.commit()

    update = RegulatoryUpdate(
        source_id=source.id,
        external_id="test-update-001",
        title="New Cybersecurity Incident Reporting Requirements",
        summary="Proposed rule requiring 24-hour breach notification for critical infrastructure",
        url="https://example.gov/doc/001",
        jurisdiction="us_federal",
        document_type="proposed_rule",
        topics=["cybersecurity", "incident-reporting"],
    )
    db.add(update)
    db.commit()
    db.refresh(update)
    return update


@pytest.fixture
def sample_profile(db):
    profile = CompanyProfile(
        name="CyberCo",
        description="Cybersecurity SaaS company",
        is_default=True,
        industries=["cybersecurity", "saas"],
        jurisdictions=["us_federal", "eu"],
        data_types_processed=["PII", "security_logs"],
        ai_systems=["threat_detection"],
        compliance_frameworks=["SOC2", "GDPR"],
        keywords=["cybersecurity", "data breach", "incident reporting", "privacy"],
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def test_keyword_assessment(db, sample_update, sample_profile):
    """Test keyword-based assessment (no API key)."""
    with patch("rcm_app.services.assessor.settings") as mock_settings:
        mock_settings.anthropic_api_key = None

        assessment = assess_update(db, sample_update, sample_profile)

        assert isinstance(assessment, ImpactAssessment)
        assert assessment.classification_method == "keyword"
        assert 1 <= assessment.relevance_score <= 5
        assert 1 <= assessment.urgency_score <= 5
        assert 1 <= assessment.compliance_effort_score <= 5
        assert 1 <= assessment.business_impact_score <= 5
        assert assessment.traffic_light in ("high", "medium", "low")
        assert assessment.explanation
        assert assessment.recommended_actions
        assert assessment.affected_departments
        # Should be high relevance given the keyword matches
        assert assessment.relevance_score >= 4


def test_llm_assessment_with_mock(db, sample_update, sample_profile):
    """Test LLM-based assessment with mocked Anthropic client."""
    mock_tool_use = MagicMock()
    mock_tool_use.type = "tool_use"
    mock_tool_use.name = "submit_assessment"
    mock_tool_use.input = {
        "relevance_score": 5,
        "urgency_score": 4,
        "compliance_effort_score": 3,
        "business_impact_score": 4,
        "explanation": "This proposed rule directly impacts cybersecurity companies.",
        "recommended_actions": [
            "Review proposed reporting timeline",
            "Assess current incident response procedures",
            "Prepare public comment if appropriate",
        ],
        "affected_departments": ["security", "legal", "compliance", "engineering"],
    }

    mock_response = MagicMock()
    mock_response.content = [mock_tool_use]

    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response

    with (
        patch("rcm_app.services.assessor.settings") as mock_settings,
        patch("rcm_app.services.assessor.anthropic.Anthropic", return_value=mock_client),
    ):
        mock_settings.anthropic_api_key = "test-key"

        assessment = assess_update(db, sample_update, sample_profile)

        assert assessment.classification_method == "llm"
        assert assessment.relevance_score == 5
        assert assessment.urgency_score == 4
        assert assessment.compliance_effort_score == 3
        assert assessment.business_impact_score == 4
        assert "directly impacts" in assessment.explanation
        assert len(assessment.recommended_actions) == 3
        assert "security" in assessment.affected_departments


def test_llm_fallback_on_error(db, sample_update, sample_profile):
    """Test that LLM failure falls back to keyword assessment."""
    with (
        patch("rcm_app.services.assessor.settings") as mock_settings,
        patch(
            "rcm_app.services.assessor.anthropic.Anthropic",
            side_effect=Exception("API error"),
        ),
    ):
        mock_settings.anthropic_api_key = "test-key"

        assessment = assess_update(db, sample_update, sample_profile)

        assert assessment.classification_method == "keyword"
        assert assessment.relevance_score >= 1
