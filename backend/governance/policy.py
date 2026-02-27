"""
PRAMANIKA — Governance: Policy Registry & Simulation
Policy versioning, change workflow, and impact simulation.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from db.models import DecisionPolicy, EvaluationResult


def create_policy(
    db: Session,
    policy_version: str,
    min_accept_probability: float,
    max_similarity_allowed: float,
    density_penalty_weight: float,
    semantic_weight: float,
    phonetic_weight: float,
    structural_weight: float,
    string_weight: float,
    approved_by: str,
    approval_reference: Optional[str] = None,
    justification: Optional[str] = None,
) -> DecisionPolicy:
    """Create a new policy version (deactivates previous active)."""
    # Deactivate current active policy
    db.query(DecisionPolicy).filter(
        DecisionPolicy.is_active == True
    ).update({"is_active": False, "effective_to": datetime.utcnow()})

    policy = DecisionPolicy(
        policy_version=policy_version,
        min_accept_probability=min_accept_probability,
        max_similarity_allowed=max_similarity_allowed,
        density_penalty_weight=density_penalty_weight,
        semantic_weight=semantic_weight,
        phonetic_weight=phonetic_weight,
        structural_weight=structural_weight,
        string_weight=string_weight,
        effective_from=datetime.utcnow(),
        approved_by=approved_by,
        approval_reference=approval_reference,
        justification=justification,
        is_active=True,
    )
    db.add(policy)
    db.commit()
    return policy


def get_policy_history(db: Session) -> list[dict]:
    """Get all policy versions in chronological order."""
    policies = db.query(DecisionPolicy).order_by(
        DecisionPolicy.effective_from.desc()
    ).all()

    return [
        {
            "id": p.id,
            "policy_version": p.policy_version,
            "min_accept_probability": p.min_accept_probability,
            "max_similarity_allowed": p.max_similarity_allowed,
            "density_penalty_weight": p.density_penalty_weight,
            "semantic_weight": p.semantic_weight,
            "phonetic_weight": p.phonetic_weight,
            "structural_weight": p.structural_weight,
            "string_weight": p.string_weight,
            "effective_from": p.effective_from.isoformat(),
            "effective_to": p.effective_to.isoformat() if p.effective_to else None,
            "approved_by": p.approved_by,
            "approval_reference": p.approval_reference,
            "justification": p.justification,
            "is_active": p.is_active,
        }
        for p in policies
    ]


def simulate_policy_impact(
    db: Session,
    new_min_probability: float,
    new_max_similarity: float,
) -> dict:
    """
    Simulate impact of new thresholds on historical evaluations.
    Shows how many decisions would change.
    """
    evaluations = db.query(EvaluationResult).all()

    if not evaluations:
        return {"total": 0, "would_change": 0, "change_percentage": 0}

    from config import RISK_BANDS
    changes = 0
    details = []

    for ev in evaluations:
        current_band = ev.risk_band
        prob = ev.probability

        # Simulate: would this decision change with new thresholds?
        if prob < new_min_probability and current_band != "safe":
            changes += 1
            details.append({
                "id": ev.id,
                "current": current_band,
                "would_become": "safe",
                "probability": prob,
            })
        elif ev.max_similarity > new_max_similarity and current_band == "safe":
            changes += 1
            details.append({
                "id": ev.id,
                "current": current_band,
                "would_become": "moderate",
                "probability": prob,
            })

    return {
        "total_evaluations": len(evaluations),
        "would_change": changes,
        "change_percentage": round(changes / max(len(evaluations), 1) * 100, 1),
        "details": details[:50],
    }
