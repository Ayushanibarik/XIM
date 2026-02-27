"""
PRAMANIKA — Governance: Model Drift Monitoring
Approval rate shifts, similarity distribution changes,
override frequency tracking, and retraining triggers.
"""
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from db.models import EvaluationResult, ReviewOverride, Application


def compute_drift_metrics(db: Session, days: int = 30) -> dict:
    """
    Compute drift indicators over the specified period.
    """
    cutoff = datetime.utcnow() - timedelta(days=days)

    # Recent evaluations
    recent = db.query(EvaluationResult).filter(
        EvaluationResult.created_at >= cutoff
    ).all()

    # Older evaluations (for comparison)
    older = db.query(EvaluationResult).filter(
        EvaluationResult.created_at < cutoff
    ).all()

    if not recent:
        return {
            "period_days": days,
            "recent_count": 0,
            "drift_detected": False,
            "indicators": {},
        }

    # Approval rate (safe decisions)
    recent_safe = sum(1 for e in recent if e.risk_band == "safe")
    recent_approval_rate = recent_safe / len(recent)

    older_safe = sum(1 for e in older if e.risk_band == "safe") if older else 0
    older_approval_rate = older_safe / max(len(older), 1) if older else recent_approval_rate

    approval_shift = abs(recent_approval_rate - older_approval_rate)

    # Similarity distribution
    recent_sims = [e.max_similarity for e in recent if e.max_similarity is not None]
    older_sims = [e.max_similarity for e in older if e.max_similarity is not None]

    recent_mean_sim = sum(recent_sims) / max(len(recent_sims), 1)
    older_mean_sim = sum(older_sims) / max(len(older_sims), 1) if older_sims else recent_mean_sim
    similarity_shift = abs(recent_mean_sim - older_mean_sim)

    # Override frequency
    recent_overrides = db.query(ReviewOverride).filter(
        ReviewOverride.created_at >= cutoff
    ).count()
    override_rate = recent_overrides / max(len(recent), 1)

    # Probability distribution
    recent_probs = [e.probability for e in recent]
    avg_prob = sum(recent_probs) / max(len(recent_probs), 1)

    # Drift detection
    drift_detected = (
        approval_shift > 0.10
        or similarity_shift > 0.05
        or override_rate > 0.15
    )

    return {
        "period_days": days,
        "recent_count": len(recent),
        "older_count": len(older),
        "drift_detected": drift_detected,
        "indicators": {
            "approval_rate": {
                "recent": round(recent_approval_rate, 4),
                "previous": round(older_approval_rate, 4),
                "shift": round(approval_shift, 4),
                "alert": approval_shift > 0.10,
            },
            "similarity_distribution": {
                "recent_mean": round(recent_mean_sim, 4),
                "previous_mean": round(older_mean_sim, 4),
                "shift": round(similarity_shift, 4),
                "alert": similarity_shift > 0.05,
            },
            "override_rate": {
                "count": recent_overrides,
                "rate": round(override_rate, 4),
                "alert": override_rate > 0.15,
            },
            "average_probability": round(avg_prob, 4),
        },
        "recommendation": "Retrain model" if drift_detected else "No action needed",
        "computed_at": datetime.utcnow().isoformat(),
    }
