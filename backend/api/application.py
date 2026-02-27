from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta

from db.database import get_db
from db.models import Application, User
from api.auth import get_current_user

router = APIRouter()

class ApplicationActionRequest(BaseModel):
    action: str  # "REJECT", "APPROVE", "REQUIRE_CORRECTION", "RECEIVE_REPLY"
    notes: Optional[str] = None

@router.get("/workflow/pending")
def get_pending_workflows(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get applications that are in a pending state, or awaiting correction deadlines.
    """
    if current_user.role not in ["reviewer", "supervisor", "admin"]:
        raise HTTPException(status_code=403, detail="Unauthorized")
        
    apps = db.query(Application).filter(
        Application.status.in_([
            "PENDING", 
            "EVALUATED", 
            "CORRECTION_REQUIRED_5_DAY", 
            "REPLY_PENDING_10_DAY"
        ])
    ).order_by(Application.created_at.desc()).all()
    
    return [
        {
            "id": app.id,
            "title": app.submitted_title,
            "status": app.status,
            "applicant_name": app.applicant_name,
            "created_at": app.created_at.isoformat(),
            "deadline": app.workflow_deadline.isoformat() if app.workflow_deadline else None,
            "is_overdue": app.workflow_deadline < datetime.utcnow() if app.workflow_deadline else False
        }
        for app in apps
    ]

@router.post("/{app_id}/workflow")
def update_application_workflow(
    app_id: int,
    request: ApplicationActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Transition an application through the PRP Act 2023 workflow states.
    """
    if current_user.role not in ["supervisor", "admin"]:
        raise HTTPException(status_code=403, detail="Only supervisors can issue formal notices")
        
    app = db.query(Application).filter(Application.id == app_id).first()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
        
    if request.action == "APPROVE":
        app.status = "APPROVED"
        app.workflow_deadline = None
    elif request.action == "REJECT":
        app.status = "REJECTED"
        app.workflow_deadline = None
    elif request.action == "REQUIRE_CORRECTION":
        app.status = "CORRECTION_REQUIRED_5_DAY"
        app.workflow_deadline = datetime.utcnow() + timedelta(days=5)
    elif request.action == "RECEIVE_REPLY":
        if app.status != "CORRECTION_REQUIRED_5_DAY":
            raise HTTPException(status_code=400, detail="Cannot receive reply unless in correction state")
        app.status = "REPLY_PENDING_10_DAY"
        app.workflow_deadline = datetime.utcnow() + timedelta(days=10)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown action: {request.action}")
        
    # We could log this in an audit trail if required
    
    db.commit()
    return {"status": "success", "new_state": app.status, "deadline": app.workflow_deadline}
