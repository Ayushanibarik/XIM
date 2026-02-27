"""
PRAMANIKA — API: Title Evaluation Routes
Main evaluation endpoint and detail retrieval.
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional
import io
import csv
from pypdf import PdfReader
import re

from db.database import get_db
from db.models import User, EvaluationResult, Application, SimilarityDetail
from auth.rbac import get_current_user, require_role
from core.pipeline import evaluate_title
from governance.audit import log_audit_event

router = APIRouter(prefix="/api/evaluate", tags=["Evaluation"])


class EvaluateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=500)
    applicant_name: Optional[str] = None
    periodicity: Optional[str] = None
    state: Optional[str] = None


@router.post("")
async def evaluate(
    request: EvaluateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("reviewer", "supervisor", "admin")),
):
    """Evaluate a publication title through the full pipeline."""
    try:
        result = evaluate_title(
            title=request.title,
            db=db,
            background_tasks=background_tasks,
            applicant_name=request.applicant_name,
            periodicity=request.periodicity,
            state=request.state,
            user_id=current_user.id,
        )

        log_audit_event(
            db, "evaluation", f"Evaluated title: {request.title}",
            "application", result["application_id"], current_user.id,
            details={"decision": result["decision"], "probability": result["probability"]},
        )

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def evaluate_upload(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("reviewer", "supervisor", "admin")),
):
    """Evaluate a title extracted from an uploaded CSV or PDF file."""
    try:
        content = await file.read()
        extracted_title = None

        if file.filename.lower().endswith(".csv"):
            decoded_content = content.decode('utf-8', errors='replace')
            csv_reader = csv.DictReader(io.StringIO(decoded_content))
            
            # Find a suitable title column
            title_col = None
            if csv_reader.fieldnames:
                for col in csv_reader.fieldnames:
                    if "title" in col.lower() or "name" in col.lower():
                        title_col = col
                        break
                
                if title_col:
                    for row in csv_reader:
                        val = row.get(title_col, "").strip()
                        if val:
                            extracted_title = val
                            break
                            
        elif file.filename.lower().endswith(".pdf"):
            pdf = PdfReader(io.BytesIO(content))
            text = ""
            for page in pdf.pages:
                text += page.extract_text() + "\n"
                
            # Heuristics to find title
            # Look for "Title: <something>" or "Name of Publication: <something>"
            match = re.search(r'(?i)(?:title|name of publication|proposed title)[\s]*:[\s]*([^\n]+)', text)
            if match:
                extracted_title = match.group(1).strip()
            else:
                # Fallback: take first non-empty line with words
                lines = [line.strip() for line in text.split('\n') if line.strip()]
                for line in lines:
                    if len(line) > 3:  # Just a basic sanity check
                        extracted_title = line
                        break

        if not extracted_title:
            raise HTTPException(status_code=400, detail="Could not extract a valid title from the uploaded file.")
            
        # Call the standard evaluation logic
        result = evaluate_title(
            title=extracted_title,
            db=db,
            background_tasks=background_tasks,
            user_id=current_user.id,
        )

        log_audit_event(
            db, "evaluation_upload", f"Evaluated title from file: {extracted_title}",
            "application", result["application_id"], current_user.id,
            details={"decision": result["decision"], "file": file.filename},
        )

        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File processing failed: {str(e)}")


@router.get("/{evaluation_id}")
async def get_evaluation(
    evaluation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("reviewer", "supervisor", "admin")),
):
    """Get detailed evaluation result."""
    evaluation = db.query(EvaluationResult).filter(
        EvaluationResult.id == evaluation_id
    ).first()

    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")

    application = db.query(Application).filter(
        Application.id == evaluation.application_id
    ).first()

    details = db.query(SimilarityDetail).filter(
        SimilarityDetail.evaluation_id == evaluation_id
    ).order_by(SimilarityDetail.combined_score.desc()).all()

    return {
        "evaluation": {
            "id": evaluation.id,
            "decision": evaluation.decision,
            "probability": evaluation.probability,
            "risk_band": evaluation.risk_band,
            "confidence_band": evaluation.confidence_band,
            "uncertainty_lower": evaluation.uncertainty_lower,
            "uncertainty_upper": evaluation.uncertainty_upper,
            "primary_conflict_title": evaluation.primary_conflict_title,
            "primary_conflict_score": evaluation.primary_conflict_score,
            "feature_vector": evaluation.feature_vector,
            "max_similarity": evaluation.max_similarity,
            "explanation_trace": evaluation.explanation_trace,
            "rule_triggers": evaluation.rule_triggers,
            "model_version": evaluation.model_version,
            "policy_version": evaluation.policy_version,
            "processing_time_ms": evaluation.processing_time_ms,
            "created_at": evaluation.created_at.isoformat(),
        },
        "application": {
            "id": application.id,
            "submitted_title": application.submitted_title,
            "normalized_title": application.normalized_title,
            "language": application.language,
            "status": application.status,
        },
        "similarity_details": [
            {
                "title": d.registered_title_text,
                "combined_score": d.combined_score,
                "string_similarity": d.string_similarity,
                "phonetic_similarity": d.phonetic_similarity,
                "semantic_similarity": d.semantic_similarity,
                "structural_similarity": d.structural_similarity,
                "cross_language_similarity": d.cross_language_similarity,
            }
            for d in details
        ],
    }
