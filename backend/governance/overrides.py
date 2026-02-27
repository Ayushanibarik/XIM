"""
PRAMANIKA — Governance: Override Feedback Loop
Structured override management with reason taxonomy,
override monitoring, and confidence band detection.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from db.models import ReviewOverride, EvaluationResult, Application
from config import OVERRIDE_REASON_CODES


def record_override(
    db: Session,
    application_id: int,
    reviewer_decision: str,
    override_reason_code: str,
    reviewer_id: int,
    override_notes: Optional[str] = None,
) -> dict:
    """Record a reviewer override with structured reason."""
    evaluation = db.query(EvaluationResult).filter(
        EvaluationResult.application_id == application_id
    ).first()

    if not evaluation:
        raise ValueError(f"No evaluation found for application {application_id}")

    if override_reason_code not in OVERRIDE_REASON_CODES:
        raise ValueError(f"Invalid reason code. Valid: {OVERRIDE_REASON_CODES}")

    override = ReviewOverride(
        application_id=application_id,
        model_decision=evaluation.decision,
        model_probability=evaluation.probability,
        reviewer_decision=reviewer_decision,
        override_reason_code=override_reason_code,
        override_notes=override_notes,
        reviewer_id=reviewer_id,
    )
    db.add(override)

    # Update application status
    app = db.query(Application).filter(Application.id == application_id).first()
    if app:
        app.status = "overridden"

    db.commit()

    return {
        "override_id": override.id,
        "application_id": application_id,
        "model_decision": evaluation.decision,
        "reviewer_decision": reviewer_decision,
        "reason_code": override_reason_code,
    }


def get_override_metrics(db: Session) -> dict:
    """Compute override monitoring metrics."""
    overrides = db.query(ReviewOverride).all()
    total_evaluations = db.query(EvaluationResult).count()

    if not overrides:
        return {
            "total_overrides": 0,
            "override_rate": 0,
            "by_reason": {},
            "by_direction": {},
            "uncertainty_zone_overrides": 0,
        }

    # By reason code
    by_reason = {}
    for o in overrides:
        code = o.override_reason_code
        by_reason[code] = by_reason.get(code, 0) + 1

    # By direction (escalated vs de-escalated)
    risk_order = {"Safe": 0, "Moderate Risk": 1, "High Risk": 2, "Critical Conflict": 3}
    escalated = 0
    deescalated = 0
    uncertainty_zone = 0

    for o in overrides:
        model_risk = risk_order.get(o.model_decision, 0)
        reviewer_risk = risk_order.get(o.reviewer_decision, 0)
        if reviewer_risk > model_risk:
            escalated += 1
        elif reviewer_risk < model_risk:
            deescalated += 1

        # Track overrides in uncertainty zone (0.45-0.60)
        if 0.45 <= o.model_probability <= 0.60:
            uncertainty_zone += 1

    return {
        "total_overrides": len(overrides),
        "total_evaluations": total_evaluations,
        "override_rate": round(len(overrides) / max(total_evaluations, 1), 4),
        "by_reason": by_reason,
        "by_direction": {
            "escalated": escalated,
            "de_escalated": deescalated,
            "same_level": len(overrides) - escalated - deescalated,
        },
        "uncertainty_zone_overrides": uncertainty_zone,
        "uncertainty_zone_rate": round(
            uncertainty_zone / max(len(overrides), 1), 4
        ),
    }


def get_overrides_list(db: Session, limit: int = 100) -> list[dict]:
    """Get list of override events."""
    overrides = db.query(ReviewOverride).order_by(
        ReviewOverride.created_at.desc()
    ).limit(limit).all()

    return [
        {
            "id": o.id,
            "application_id": o.application_id,
            "model_decision": o.model_decision,
            "model_probability": o.model_probability,
            "reviewer_decision": o.reviewer_decision,
            "reason_code": o.override_reason_code,
            "notes": o.override_notes,
            "reviewer_id": o.reviewer_id,
            "created_at": o.created_at.isoformat(),
        }
        for o in overrides
    ]
