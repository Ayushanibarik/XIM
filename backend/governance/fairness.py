"""
PRAMANIKA — Governance: Fairness Analytics
Bias detection, approval rate parity, calibration error by language,
and fairness alert generation.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from db.models import EvaluationResult, Application, FairnessReport
from config import (
    FAIRNESS_APPROVAL_RATE_THRESHOLD,
    FAIRNESS_CALIBRATION_ERROR_THRESHOLD,
    FAIRNESS_FALSE_REJECTION_GAP,
)


def compute_fairness_metrics(db: Session, period: Optional[str] = None) -> dict:
    """
    Compute fairness metrics across languages for current period.
    """
    apps = db.query(Application).all()
    lang_stats: dict = {}

    for app in apps:
        ev = db.query(EvaluationResult).filter(
            EvaluationResult.application_id == app.id
        ).first()
        if not ev:
            continue
        lang = app.language or "unknown"
        if lang not in lang_stats:
            lang_stats[lang] = {"total": 0, "safe": 0, "probs": []}
        lang_stats[lang]["total"] += 1
        lang_stats[lang]["probs"].append(ev.probability)
        if ev.risk_band == "safe":
            lang_stats[lang]["safe"] += 1

    by_language: dict = {}
    for lang, stats in lang_stats.items():
        total = stats["total"]
        safe = stats["safe"]
        approval_rate = safe / max(total, 1)
        avg_prob = sum(stats["probs"]) / max(len(stats["probs"]), 1)
        by_language[lang] = {
            "total_evaluations": total,
            "approval_rate": round(approval_rate, 4),
            "avg_probability": round(avg_prob, 4),
            "false_rejection_rate": round(1 - approval_rate, 4),
        }

    return _analyze_fairness(by_language)


def _analyze_fairness(by_language: dict) -> dict:
    """Analyze fairness metrics and check for alerts."""
    if not by_language:
        return {"by_language": {}, "alerts": [], "overall_fair": True}

    approval_rates = [v["approval_rate"] for v in by_language.values()]
    max_rate = max(approval_rates) if approval_rates else 0
    min_rate = min(approval_rates) if approval_rates else 0
    rate_gap = max_rate - min_rate

    alerts = []
    if rate_gap > FAIRNESS_APPROVAL_RATE_THRESHOLD:
        alerts.append({
            "type": "approval_rate_disparity",
            "severity": "high",
            "message": f"Approval rate gap of {rate_gap:.1%} exceeds threshold of {FAIRNESS_APPROVAL_RATE_THRESHOLD:.0%}",
            "value": rate_gap,
        })

    return {
        "by_language": by_language,
        "approval_rate_gap": round(rate_gap, 4),
        "alerts": alerts,
        "overall_fair": len(alerts) == 0,
        "computed_at": datetime.utcnow().isoformat(),
    }


def save_fairness_report(db: Session, metrics: dict, period: str):
    """Persist fairness report for historical tracking."""
    for lang, stats in metrics.get("by_language", {}).items():
        report = FairnessReport(
            report_period=period,
            language=lang,
            total_evaluations=stats["total_evaluations"],
            approval_rate=stats["approval_rate"],
            false_rejection_rate=stats.get("false_rejection_rate"),
            calibration_error=stats.get("calibration_error"),
            mean_similarity=stats.get("avg_probability"),
            alert_triggered=len(metrics.get("alerts", [])) > 0,
            alert_details=str(metrics.get("alerts", [])),
        )
        db.add(report)
    db.commit()
