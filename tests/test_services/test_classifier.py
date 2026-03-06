from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.regulatory_update import RegulatoryUpdate
from rcm_app.services.classifier import classify_relevance_keyword


def _make_update(**kwargs) -> RegulatoryUpdate:
    defaults = {
        "source_id": 1,
        "external_id": "test-001",
        "title": "Test Update",
        "summary": None,
        "full_text": None,
        "url": "https://example.com",
        "jurisdiction": "us_federal",
        "topics": None,
    }
    defaults.update(kwargs)
    return RegulatoryUpdate(**defaults)


def _make_profile(**kwargs) -> CompanyProfile:
    defaults = {
        "name": "Test Co",
        "industries": ["cybersecurity"],
        "jurisdictions": ["us_federal"],
        "data_types_processed": ["PII"],
        "compliance_frameworks": ["GDPR", "SOC2"],
        "keywords": ["data breach", "cybersecurity", "privacy"],
    }
    defaults.update(kwargs)
    return CompanyProfile(**defaults)


def test_high_relevance_many_matches():
    update = _make_update(
        title="New Cybersecurity Data Breach Reporting Requirements",
        summary="Privacy regulations affecting PII processing for GDPR compliance",
        jurisdiction="us_federal",
    )
    profile = _make_profile()
    score = classify_relevance_keyword(update, profile)
    assert score >= 4


def test_low_relevance_no_matches():
    update = _make_update(
        title="Agricultural Subsidy Reform Act",
        summary="Changes to farming subsidies in the midwest region",
        jurisdiction="us_federal",
    )
    profile = _make_profile()
    score = classify_relevance_keyword(update, profile)
    assert score <= 2


def test_jurisdiction_boost():
    update = _make_update(
        title="General Administrative Notice",
        summary="Routine administrative update",
        jurisdiction="us_federal",
    )
    profile = _make_profile(
        keywords=[],
        industries=[],
        compliance_frameworks=[],
        data_types_processed=[],
        jurisdictions=["us_federal"],
    )
    score = classify_relevance_keyword(update, profile)
    # With no keyword matches but jurisdiction match, should get moderate score
    assert score >= 3


def test_no_jurisdiction_no_keywords():
    update = _make_update(
        title="Some regulation",
        summary="Details",
        jurisdiction="eu",
    )
    profile = _make_profile(
        keywords=[],
        industries=[],
        compliance_frameworks=[],
        data_types_processed=[],
        jurisdictions=["us_federal"],
    )
    score = classify_relevance_keyword(update, profile)
    assert score == 1
