"""Relevance classification — keyword-based fallback and LLM-powered.

Keyword mode works without an API key. LLM mode is used in Phase 3.
"""

import logging
import re

from rcm_app.models.company_profile import CompanyProfile
from rcm_app.models.regulatory_update import RegulatoryUpdate

logger = logging.getLogger(__name__)


def classify_relevance_keyword(
    update: RegulatoryUpdate,
    profile: CompanyProfile,
) -> int:
    """Classify relevance using keyword matching. Returns score 1-5."""
    text = _build_search_text(update)
    match_count = 0
    total_terms = 0

    # Check keywords
    for keyword in profile.keywords or []:
        total_terms += 1
        if _term_in_text(keyword, text):
            match_count += 1

    # Check industries
    for industry in profile.industries or []:
        total_terms += 1
        if _term_in_text(industry, text):
            match_count += 1

    # Check compliance frameworks
    for framework in profile.compliance_frameworks or []:
        total_terms += 1
        if _term_in_text(framework, text):
            match_count += 1

    # Check data types
    for data_type in profile.data_types_processed or []:
        total_terms += 1
        if _term_in_text(data_type, text):
            match_count += 1

    # Check jurisdiction match
    jurisdiction_match = update.jurisdiction in (profile.jurisdictions or [])

    if total_terms == 0:
        return 3 if jurisdiction_match else 1

    ratio = match_count / total_terms

    # Base score from keyword ratio
    if ratio >= 0.4:
        score = 5
    elif ratio >= 0.25:
        score = 4
    elif ratio >= 0.15:
        score = 3
    elif ratio >= 0.05:
        score = 2
    else:
        score = 1

    # Boost for jurisdiction match
    if jurisdiction_match and score < 5:
        score += 1

    return min(score, 5)


def _build_search_text(update: RegulatoryUpdate) -> str:
    """Combine update fields into a single searchable text."""
    parts = [
        update.title or "",
        update.summary or "",
        update.full_text or "",
    ]
    if update.topics:
        parts.extend(update.topics)
    return " ".join(parts).lower()


def _term_in_text(term: str, text: str) -> bool:
    """Check if a term appears in text (case-insensitive, word boundary aware)."""
    # Replace underscores and hyphens with spaces for flexible matching
    normalized_term = term.lower().replace("_", " ").replace("-", " ")
    normalized_text = text.replace("_", " ").replace("-", " ")

    # Try exact match first, then word boundary match
    if normalized_term in normalized_text:
        return True

    # Try matching individual words for multi-word terms
    words = normalized_term.split()
    if len(words) > 1:
        return all(word in normalized_text for word in words)

    return False
