"""
PRAMANIKA — Layers 7-8: Decision Governance + Risk Categorization
Policy-aware decision logic with:
  - Active policy version lookup
  - Risk band classification (Safe / Moderate / High / Critical)
  - Confidence band assignment (Low / Medium / High)
  - Legal-compliant explanation trace
  - Density penalty application
"""
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime

from config import RISK_BANDS, CONFIDENCE_BANDS, LEGAL_DISCLAIMER, CONTROLLED_VOCABULARY
from db.models import DecisionPolicy


def get_active_policy(db: Session) -> Optional[DecisionPolicy]:
    """Fetch the currently active decision policy."""
    return (
        db.query(DecisionPolicy)
        .filter(DecisionPolicy.is_active == True)
        .filter(DecisionPolicy.effective_from <= datetime.utcnow())
        .filter(
            (DecisionPolicy.effective_to == None)
            | (DecisionPolicy.effective_to >= datetime.utcnow())
        )
        .order_by(DecisionPolicy.effective_from.desc())
        .first()
    )


def classify_risk(probability: float) -> dict:
    """
    Classify probability into risk band:
      Safe (0-0.30) | Moderate (0.30-0.60) | High (0.60-0.85) | Critical (0.85-1.0)
    """
    for band_key, band in RISK_BANDS.items():
        if band["min"] <= probability < band["max"] or (band_key == "critical" and probability >= band["min"]):
            return {
                "band": band_key,
                "label": band["label"],
                "color": band["color"],
            }

    return {"band": "safe", "label": "Safe", "color": "#22c55e"}


def classify_confidence(uncertainty_range: float) -> str:
    """
    Classify prediction confidence based on uncertainty spread.
    """
    if uncertainty_range <= CONFIDENCE_BANDS["high"]["max_variance"]:
        return "High"
    elif uncertainty_range <= CONFIDENCE_BANDS["medium"]["max_variance"]:
        return "Medium"
    else:
        return "Low"


def apply_legal_language(text: str) -> str:
    """Replace non-compliant terms with controlled vocabulary."""
    result = text
    for bad_term, safe_term in CONTROLLED_VOCABULARY.items():
        result = result.replace(bad_term, safe_term)
    return result


def generate_explanation(
    features: dict,
    rule_results: dict,
    similarity_results: list[dict],
    model_output: dict,
    risk: dict,
    primary_conflict: Optional[dict] = None,
) -> list[dict]:
    """
    Generate a human-readable, legally compliant explanation trace.
    Each step in the pipeline is documented.
    """
    trace = []

    # 1. Similarity summary
    max_sim = features.get("max_similarity", 0)
    avg_sim = features.get("avg_similarity", 0)
    conflict_density = features.get("conflict_density", 0)

    sim_msg = f"Maximum similarity score: {max_sim:.1%}"
    if primary_conflict:
        sim_msg += f" (with '{primary_conflict.get('title', 'N/A')}')"
    trace.append({
        "step": "Similarity Analysis",
        "detail": apply_legal_language(sim_msg),
        "value": max_sim,
    })

    # 2. Conflict density
    if conflict_density > 0:
        trace.append({
            "step": "Conflict Density",
            "detail": f"Cumulative conflict density: {conflict_density:.3f}. "
                      f"Average similarity among candidates: {avg_sim:.1%}.",
            "value": conflict_density,
        })

    # 3. Rule engine
    triggered = rule_results.get("triggered", [])
    if triggered:
        for rule in triggered:
            trace.append({
                "step": f"Rule: {rule['rule']}",
                "detail": apply_legal_language(rule.get("message", "Rule triggered")),
                "value": rule.get("severity", "moderate"),
            })
    else:
        trace.append({
            "step": "Rule Engine",
            "detail": "No rule violations detected.",
            "value": "clear",
        })

    # 4. ML prediction
    prob = model_output.get("probability", 0)
    trace.append({
        "step": "Probability Estimate",
        "detail": f"Conflict probability estimate: {prob:.1%} "
                  f"(±{model_output.get('uncertainty_upper', prob) - prob:.1%}). "
                  f"Model: {model_output.get('model_version', 'N/A')}.",
        "value": prob,
    })

    # 5. Risk classification
    trace.append({
        "step": "Risk Classification",
        "detail": f"Risk assessment: {risk['label']}.",
        "value": risk["band"],
    })

    # 6. Top feature contributions
    contributions = model_output.get("feature_contributions", {})
    top_features = sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True)[:3]
    if top_features:
        top_str = ", ".join([f"{name}: {val:+.3f}" for name, val in top_features])
        trace.append({
            "step": "Key Factors",
            "detail": f"Primary contributing factors: {top_str}.",
            "value": dict(top_features),
        })

    # 7. Legal disclaimer
    trace.append({
        "step": "Disclaimer",
        "detail": LEGAL_DISCLAIMER,
        "value": "legal",
    })

    return trace


def make_decision(
    features: dict,
    model_output: dict,
    rule_results: dict,
    similarity_results: list[dict],
    policy: Optional[DecisionPolicy] = None,
    primary_conflict: Optional[dict] = None,
) -> dict:
    """
    Final decision logic integrating ML probability, rules, and policy thresholds.

    Returns complete decision with risk band, confidence, explanation, and audit fields.
    """
    probability = model_output["probability"]
    uncertainty_range = model_output["uncertainty_upper"] - model_output["uncertainty_lower"]

    # Apply policy adjustments
    if policy:
        # Density penalty
        density = features.get("conflict_density", 0)
        if density > 0 and policy.density_penalty_weight > 0:
            density_penalty = min(density * policy.density_penalty_weight * 0.05, 0.15)
            probability = min(probability + density_penalty, 0.99)

    # Rule override: critical rules force high probability
    if rule_results.get("max_severity") == "critical":
        probability = max(probability, 0.90)
    elif rule_results.get("max_severity") == "high":
        probability = max(probability, 0.70)

    # Risk classification
    risk = classify_risk(probability)
    confidence = classify_confidence(uncertainty_range)

    # Generate explanation trace
    explanation = generate_explanation(
        features, rule_results, similarity_results,
        model_output, risk, primary_conflict,
    )

    # Determine decision text (advisory, never verdict)
    if risk["band"] == "safe":
        decision_text = "Low conflict likelihood — title appears available"
        verdict = "ACCEPTED"
    elif risk["band"] == "moderate":
        decision_text = "Moderate similarity detected — review recommended"
        verdict = "REJECTED"
    elif risk["band"] == "high":
        decision_text = "High similarity detected — title cannot be registered"
        verdict = "REJECTED"
    else:
        decision_text = "Critical conflict detected — title is not registrable"
        verdict = "REJECTED"

    # Verification probability: as per PRGI spec, if conflict probability is X%,
    # verification probability shall not exceed (100% - X%)
    verification_probability = round(max(0.0, 1.0 - probability), 4)

    return {
        "decision": risk["label"],
        "verdict": verdict,   # ACCEPTED or REJECTED per PRGI spec
        "decision_text": decision_text,
        "probability": round(probability, 4),
        "verification_probability": verification_probability,  # = 1 - conflict_probability
        "risk_band": risk["band"],
        "risk_color": risk["color"],
        "confidence_band": confidence,
        "uncertainty_lower": model_output["uncertainty_lower"],
        "uncertainty_upper": model_output["uncertainty_upper"],
        "explanation_trace": explanation,
        "model_version": model_output["model_version"],
        "policy_version": policy.policy_version if policy else "default",
        "disclaimer": LEGAL_DISCLAIMER,
    }
