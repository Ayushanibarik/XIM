"""
PRAMANIKA — Governance: Legal Language Templates
Legally safe, non-binding decision statement templates,
disclaimers, and controlled vocabulary enforcement.
"""
from config import LEGAL_DISCLAIMER, CONTROLLED_VOCABULARY


# ══════════════════════════════════════════════════════════════
# APPROVED DECISION STATEMENT TEMPLATES
# ══════════════════════════════════════════════════════════════
DECISION_TEMPLATES = {
    "safe": {
        "short": "Low conflict likelihood — title appears available for registration.",
        "detailed": (
            "Based on analysis of similarity scores, rule evaluations, and probabilistic modeling, "
            "the submitted title shows low likelihood of conflict with existing registered titles. "
            "No significant similarities or rule triggers were detected."
        ),
    },
    "moderate": {
        "short": "Moderate similarity detected — review recommended.",
        "detailed": (
            "The submitted title shows moderate similarity with one or more registered titles. "
            "A detailed review is recommended to assess potential conflicts. "
            "The system has identified areas of similarity that may warrant closer examination."
        ),
    },
    "high": {
        "short": "High similarity detected — detailed review recommended.",
        "detailed": (
            "Significant similarity has been detected between the submitted title and existing registrations. "
            "A thorough review by the authorized reviewing authority is recommended. "
            "Multiple similarity dimensions indicate potential conflict."
        ),
    },
    "critical": {
        "short": "Critical conflict detected — thorough review required.",
        "detailed": (
            "The submitted title shows very high similarity with existing registered titles "
            "and/or has triggered critical rule checks. An in-depth review by the authorized "
            "reviewing authority is strongly recommended before proceeding."
        ),
    },
}


def get_decision_statement(risk_band: str, detailed: bool = False) -> str:
    """Get the legally approved decision statement for a risk band."""
    template = DECISION_TEMPLATES.get(risk_band, DECISION_TEMPLATES["safe"])
    return template["detailed"] if detailed else template["short"]


def apply_controlled_vocabulary(text: str) -> str:
    """Replace non-compliant terms with controlled vocabulary."""
    result = text
    for bad_term, safe_term in CONTROLLED_VOCABULARY.items():
        result = result.replace(bad_term, safe_term)
    return result


def get_full_disclaimer() -> str:
    """Return the standard legal disclaimer."""
    return LEGAL_DISCLAIMER


# ══════════════════════════════════════════════════════════════
# LANGUAGE CLASSIFICATION
# ══════════════════════════════════════════════════════════════
MESSAGE_TYPES = {
    "analytical": "Describes similarity findings",
    "probabilistic": "Expresses likelihood",
    "advisory": "Suggests review attention",
    "informational": "Describes rules and system status",
}

PROHIBITED_LANGUAGE = [
    "rejected",
    "denied",
    "will not be approved",
    "application denied",
    "title rejected",
    "violation found",
    "duplicate detected",
]


def validate_output_language(text: str) -> dict:
    """Validate that output text doesn't contain prohibited language."""
    violations = []
    for term in PROHIBITED_LANGUAGE:
        if term.lower() in text.lower():
            violations.append(term)

    return {
        "compliant": len(violations) == 0,
        "violations": violations,
        "corrected": apply_controlled_vocabulary(text) if violations else text,
    }
