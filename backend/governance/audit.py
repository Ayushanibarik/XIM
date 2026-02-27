"""
PRAMANIKA — Governance: Audit Trail
Complete audit logging and decision reconstruction.
"""
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from db.models import AuditLog, EvaluationResult, Application, SimilarityDetail


def log_audit_event(
    db: Session,
    event_type: str,
    action: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
    user_id: Optional[int] = None,
    details: Optional[dict] = None,
    ip_address: Optional[str] = None,
):
    """Log an audit event."""
    entry = AuditLog(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        user_id=user_id,
        action=action,
        details=details,
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry


def reconstruct_decision(db: Session, evaluation_id: int) -> Optional[dict]:
    """
    Full decision reconstruction for audit review.
    Returns every field needed to reproduce the decision.
    """
    evaluation = db.query(EvaluationResult).filter(
        EvaluationResult.id == evaluation_id
    ).first()

    if not evaluation:
        return None

    application = db.query(Application).filter(
        Application.id == evaluation.application_id
    ).first()

    details = db.query(SimilarityDetail).filter(
        SimilarityDetail.evaluation_id == evaluation_id
    ).all()

    return {
        "reconstruction_timestamp": datetime.utcnow().isoformat(),
        "application": {
            "id": application.id,
            "submitted_title": application.submitted_title,
            "normalized_title": application.normalized_title,
            "language": application.language,
            "periodicity": application.periodicity,
            "submitted_at": application.created_at.isoformat(),
            "submitted_by": application.submitted_by,
        },
        "evaluation": {
            "id": evaluation.id,
            "decision": evaluation.decision,
            "probability": evaluation.probability,
            "risk_band": evaluation.risk_band,
            "confidence_band": evaluation.confidence_band,
            "uncertainty_lower": evaluation.uncertainty_lower,
            "uncertainty_upper": evaluation.uncertainty_upper,
            "normalization_output": evaluation.normalization_output,
            "max_similarity": evaluation.max_similarity,
            "avg_similarity": evaluation.avg_similarity,
            "conflict_density": evaluation.conflict_density,
            "feature_vector": evaluation.feature_vector,
            "rule_triggers": evaluation.rule_triggers,
            "explanation_trace": evaluation.explanation_trace,
            "model_version": evaluation.model_version,
            "policy_version": evaluation.policy_version,
            "primary_conflict_title": evaluation.primary_conflict_title,
            "primary_conflict_score": evaluation.primary_conflict_score,
            "processing_time_ms": evaluation.processing_time_ms,
            "evaluated_at": evaluation.created_at.isoformat(),
        },
        "similarity_details": [
            {
                "registered_title": d.registered_title_text,
                "string_similarity": d.string_similarity,
                "phonetic_similarity": d.phonetic_similarity,
                "semantic_similarity": d.semantic_similarity,
                "structural_similarity": d.structural_similarity,
                "cross_language_similarity": d.cross_language_similarity,
                "combined_score": d.combined_score,
            }
            for d in details
        ],
    }


def get_audit_logs(
    db: Session,
    event_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[dict]:
    """Retrieve audit logs with optional filtering."""
    query = db.query(AuditLog)

    if event_type:
        query = query.filter(AuditLog.event_type == event_type)

    logs = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()

    return [
        {
            "id": log.id,
            "event_type": log.event_type,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "user_id": log.user_id,
            "action": log.action,
            "details": log.details,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
