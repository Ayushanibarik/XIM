"""
PRAMANIKA — API: History, Admin, Audit, Overrides, Monitoring
Remaining API routes for the platform.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional

from db.database import get_db
from db.models import User, EvaluationResult, Application
from auth.rbac import get_current_user, require_role
from governance.audit import log_audit_event, reconstruct_decision, get_audit_logs
from governance.policy import create_policy, get_policy_history, simulate_policy_impact
from governance.fairness import compute_fairness_metrics
from governance.drift import compute_drift_metrics
from governance.overrides import record_override, get_override_metrics, get_overrides_list
from config import OVERRIDE_REASON_CODES

# ══════════════════════════════════════════════════════════════
# HISTORY
# ══════════════════════════════════════════════════════════════
history_router = APIRouter(prefix="/api/history", tags=["History"])


@history_router.get("")
async def get_history(
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("reviewer", "supervisor", "admin")),
):
    """Get evaluation history."""
    query = (
        db.query(Application, EvaluationResult)
        .outerjoin(EvaluationResult, Application.id == EvaluationResult.application_id)
        .order_by(Application.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    results = query.all()
    total = db.query(Application).count()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "items": [
            {
                "application_id": app.id,
                "submitted_title": app.submitted_title,
                "language": app.language,
                "status": app.status,
                "created_at": app.created_at.isoformat(),
                "evaluation": {
                    "id": ev.id,
                    "decision": ev.decision,
                    "probability": ev.probability,
                    "risk_band": ev.risk_band,
                    "confidence_band": ev.confidence_band,
                    "max_similarity": ev.max_similarity,
                    "processing_time_ms": ev.processing_time_ms,
                } if ev else None,
            }
            for app, ev in results
        ],
    }


# ══════════════════════════════════════════════════════════════
# ADMIN
# ══════════════════════════════════════════════════════════════
admin_router = APIRouter(prefix="/api/admin", tags=["Admin"])


class PolicyCreateRequest(BaseModel):
    policy_version: str
    min_accept_probability: float = Field(ge=0, le=1)
    max_similarity_allowed: float = Field(ge=0, le=1)
    density_penalty_weight: float = Field(ge=0, le=5)
    semantic_weight: float = Field(ge=0, le=1)
    phonetic_weight: float = Field(ge=0, le=1)
    structural_weight: float = Field(ge=0, le=1)
    string_weight: float = Field(ge=0, le=1)
    approval_reference: Optional[str] = None
    justification: Optional[str] = None


@admin_router.get("/policies")
async def list_policies(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return get_policy_history(db)


@admin_router.post("/policies")
async def create_new_policy(
    request: PolicyCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    policy = create_policy(
        db=db,
        policy_version=request.policy_version,
        min_accept_probability=request.min_accept_probability,
        max_similarity_allowed=request.max_similarity_allowed,
        density_penalty_weight=request.density_penalty_weight,
        semantic_weight=request.semantic_weight,
        phonetic_weight=request.phonetic_weight,
        structural_weight=request.structural_weight,
        string_weight=request.string_weight,
        approved_by=current_user.username,
        approval_reference=request.approval_reference,
        justification=request.justification,
    )

    log_audit_event(
        db, "policy_change", f"New policy {request.policy_version} created",
        "policy", policy.id, current_user.id,
        details={"version": request.policy_version, "justification": request.justification},
    )

    return {"status": "created", "policy_version": request.policy_version}


class SimulateRequest(BaseModel):
    min_probability: float = Field(ge=0, le=1)
    max_similarity: float = Field(ge=0, le=1)


@admin_router.post("/simulate")
async def simulate(
    request: SimulateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return simulate_policy_impact(db, request.min_probability, request.max_similarity)


@admin_router.post("/model/reload")
async def reload_model(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    from core.retrieval import get_retriever
    retriever = get_retriever()
    retriever.load_titles(db)

    log_audit_event(
        db, "model_reload", "Title index reloaded",
        "model", None, current_user.id,
    )

    return {"status": "reloaded", "title_count": retriever.title_count}


# ══════════════════════════════════════════════════════════════
# AUDIT
# ══════════════════════════════════════════════════════════════
audit_router = APIRouter(prefix="/api/audit", tags=["Audit"])


@audit_router.get("/{evaluation_id}")
async def get_audit_reconstruction(
    evaluation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    result = reconstruct_decision(db, evaluation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return result


@audit_router.get("")
async def list_audit_logs_endpoint(
    event_type: Optional[str] = None,
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return get_audit_logs(db, event_type, limit, offset)


# ══════════════════════════════════════════════════════════════
# OVERRIDES
# ══════════════════════════════════════════════════════════════
overrides_router = APIRouter(prefix="/api/overrides", tags=["Overrides"])


class OverrideRequest(BaseModel):
    application_id: int
    reviewer_decision: str
    override_reason_code: str
    override_notes: Optional[str] = None


@overrides_router.post("")
async def create_override(
    request: OverrideRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "admin")),
):
    try:
        result = record_override(
            db=db,
            application_id=request.application_id,
            reviewer_decision=request.reviewer_decision,
            override_reason_code=request.override_reason_code,
            reviewer_id=current_user.id,
            override_notes=request.override_notes,
        )

        log_audit_event(
            db, "override", f"Override on application {request.application_id}",
            "application", request.application_id, current_user.id,
            details={"reason": request.override_reason_code, "decision": request.reviewer_decision},
        )

        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@overrides_router.get("")
async def list_overrides(
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("supervisor", "admin")),
):
    return get_overrides_list(db, limit)


@overrides_router.get("/metrics")
async def override_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return get_override_metrics(db)


@overrides_router.get("/reason-codes")
async def get_reason_codes():
    return {"reason_codes": OVERRIDE_REASON_CODES}


# ══════════════════════════════════════════════════════════════
# MONITORING
# ══════════════════════════════════════════════════════════════
monitoring_router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@monitoring_router.get("/health")
async def health_check():
    from core.retrieval import get_retriever
    from core.model import get_model
    retriever = get_retriever()
    model = get_model()
    return {
        "status": "healthy",
        "titles_loaded": retriever.title_count,
        "model_version": model.version,
        "model_fitted": model.is_fitted,
    }


@monitoring_router.get("/drift")
async def drift_check(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return compute_drift_metrics(db, days)


@monitoring_router.get("/fairness")
async def fairness_check(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    return compute_fairness_metrics(db)
