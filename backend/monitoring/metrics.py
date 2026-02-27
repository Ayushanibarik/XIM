"""
PRAMANIKA — Monitoring: Operational Metrics
System health, performance tracking, and composite metrics.
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from db.models import EvaluationResult, Application, AuditLog


def get_system_metrics(db: Session) -> dict:
    """Get comprehensive system metrics."""
    now = datetime.utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)

    # Evaluation counts
    total_evaluations = db.query(EvaluationResult).count()
    today_evaluations = db.query(EvaluationResult).filter(
        EvaluationResult.created_at >= today
    ).count()
    week_evaluations = db.query(EvaluationResult).filter(
        EvaluationResult.created_at >= week_ago
    ).count()

    # Performance
    recent_evals = db.query(EvaluationResult).filter(
        EvaluationResult.created_at >= week_ago
    ).all()

    avg_latency = 0
    max_latency = 0
    if recent_evals:
        latencies = [e.processing_time_ms for e in recent_evals if e.processing_time_ms]
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            max_latency = max(latencies)

    # Decision distribution
    risk_dist = {"safe": 0, "moderate": 0, "high": 0, "critical": 0}
    all_evals = db.query(EvaluationResult).all()
    for e in all_evals:
        band = e.risk_band
        if band in risk_dist:
            risk_dist[band] += 1

    # Audit log count
    audit_count = db.query(AuditLog).count()

    return {
        "evaluations": {
            "total": total_evaluations,
            "today": today_evaluations,
            "this_week": week_evaluations,
        },
        "performance": {
            "avg_latency_ms": round(avg_latency, 1),
            "max_latency_ms": max_latency,
            "sla_compliance": avg_latency < 2000,
        },
        "risk_distribution": risk_dist,
        "audit_events": audit_count,
        "computed_at": now.isoformat(),
    }
