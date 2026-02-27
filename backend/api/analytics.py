from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy import func

from db.database import get_db
from db.models import Application, EvaluationResult, User
from api.auth import get_current_user

router = APIRouter()

@router.get("/metrics")
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns aggregated KPIs and data for the dashboard charts.
    """
    if current_user.role not in ["supervisor", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view analytics"
        )
    
    # 1. High-Level KPIs
    total_applications = db.query(Application).count()
    total_evaluations = db.query(EvaluationResult).count()
    
    # We define pending as applications without an evaluation OR explicitly pending
    # depending on workflow setup. For now, total - evaluated is truly pending.
    pending_verifications = total_applications - total_evaluations

    # Status distribution
    safe_count = db.query(EvaluationResult).filter(EvaluationResult.decision == "Safe").count()
    moderate_count = db.query(EvaluationResult).filter(EvaluationResult.decision == "Moderate Risk").count()
    critical_count = db.query(EvaluationResult).filter(EvaluationResult.decision == "Critical Conflict").count()

    # Calculate percentages for circular progress/kpis
    approval_rate = 0
    if total_evaluations > 0:
        approval_rate = round((safe_count / total_evaluations) * 100, 1)

    # 2. Daily Influx (Last 7 Days)
    # This requires grouping by date. In SQLite this can be tricky, so we'll do it playfully via Python or func.date
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    
    # Fetch recent apps
    recent_apps = db.query(Application.created_at).filter(Application.created_at >= seven_days_ago).all()
    
    # Aggregate by day string (YYYY-MM-DD)
    daily_influx = {}
    for i in range(7):
        day_str = (datetime.utcnow() - timedelta(days=6-i)).strftime("%Y-%m-%d") # 6-i to order oldest to newest
        daily_influx[day_str] = 0
        
    for app in recent_apps:
        day_str = app[0].strftime("%Y-%m-%d")
        if day_str in daily_influx:
            daily_influx[day_str] += 1
            
    # Format for charting libraries (like Recharts: [{name: 'date', value: count}])
    chart_data = [{"date": k, "applications": v} for k, v in daily_influx.items()]
    
    # 3. Frequent Rule Triggers (Mocked aggregation from eval results)
    # In a full normalized DB, we would query the specific JSON rule_results table.
    # Since it's stored as JSON in evaluation_results.rule_results, we'll parse the recent ones.
    recent_evals = db.query(EvaluationResult.rule_triggers).order_by(EvaluationResult.id.desc()).limit(100).all()
    
    rule_counts = {}
    for eval_row in recent_evals:
        results = eval_row[0]
        if results and isinstance(results, list):
            for rule in results:
                rule_name = f"Rule {rule.get('prgi_rule', '?')}: {rule.get('message', '').split(' - ')[0][:25]}..."
                rule_counts[rule_name] = rule_counts.get(rule_name, 0) + 1
        elif results and isinstance(results, dict) and "triggered" in results:
            for rule in results["triggered"]:
                rule_name = f"Rule {rule.get('prgi_rule', '?')}: {rule.get('message', '').split(' - ')[0][:25]}..."
                rule_counts[rule_name] = rule_counts.get(rule_name, 0) + 1
                
    # Sort and take top 5
    top_rules = sorted([{"name": k, "count": v} for k, v in rule_counts.items()], key=lambda x: x["count"], reverse=True)[:5]
    if not top_rules:
        top_rules = [{"name": "No violations recorded", "count": 1}] # Fallback placeholder purely for UI layout viewing

    return {
        "kpis": {
            "total_submitted": total_applications,
            "pending_verifications": pending_verifications,
            "approval_rate": approval_rate,
            "critical_flags": critical_count
        },
        "risk_distribution": [
            {"name": "Safe (Acceptable)", "value": safe_count, "fill": "#22c55e"}, # Tailwind green-500
            {"name": "Moderate (Review)", "value": moderate_count, "fill": "#f59e0b"}, # Tailwind amber-500
            {"name": "Critical (Blocked)", "value": critical_count, "fill": "#ef4444"} # Tailwind red-500
        ],
        "influx_trend": chart_data,
        "top_rules": top_rules
    }
