"""
PRAMANIKA — Full End-to-End Evaluation Pipeline
Orchestrates all layers:
  L1 → L2 → L3 → L4 → L5 → L6 → L7/L8 → Audit
Aligned with PRGI Guidelines (PRP Act 2023).
"""
import time
import concurrent.futures
from typing import Optional
from sqlalchemy.orm import Session

from core.normalizer import normalize_title, normalize_for_comparison, detect_language_hint
from core.retrieval import get_retriever
from core.similarity import compute_multi_layer_similarity
from core.rules import run_all_rules
from core.features import aggregate_features
from core.model import get_model
from core.decision import make_decision, get_active_policy
from core.nlp_enrichment import enrich_title
from db.models import Application, EvaluationResult, SimilarityDetail

from fastapi import BackgroundTasks

# ── Policy cache ──────────────────────────────────────────────
# Avoids a DB round-trip on every evaluation. TTL = 60s.
_cached_policy = None
_policy_cache_ts: float = 0.0
_POLICY_CACHE_TTL = 60  # seconds


def get_cached_policy(db: Session):
    """Return the active policy, refreshing from DB at most once per TTL."""
    global _cached_policy, _policy_cache_ts
    if time.time() - _policy_cache_ts > _POLICY_CACHE_TTL:
        _cached_policy = get_active_policy(db)
        _policy_cache_ts = time.time()
    return _cached_policy


def invalidate_policy_cache():
    """Force the policy to be re-fetched on next evaluation (call after admin policy update)."""
    global _policy_cache_ts
    _policy_cache_ts = 0.0


def evaluate_title(
    title: str,
    db: Session,
    background_tasks: BackgroundTasks,
    applicant_name: Optional[str] = None,
    periodicity: Optional[str] = None,
    state: Optional[str] = None,
    user_id: Optional[int] = None,
) -> dict:
    """
    Full evaluation pipeline for a submitted publication title.

    Pipeline:
      1. Normalize input
      2. Retrieve candidates
      3. Score multi-layer similarity
      4. Run PRGI rule engine (18 official guidelines)
      5. Aggregate features
      6. ML inference
      7. Decision governance + risk categorization
      8. Persist results

    Returns:
        Complete evaluation result dict
    """
    start_time = time.time()

    retriever = get_retriever()
    model = get_model()

    # ── L1: Normalization ─────────────────────────────────────
    normalized = normalize_title(title)
    comparison_form = normalize_for_comparison(title)
    detected_language = detect_language_hint(title)

    # ── L1b: NLP Enrichment ───────────────────────────────────
    # Runs language detection (Lingua), NER (spaCy), and POS tagging.
    # Executed in a thread pool with a hard 50ms timeout to keep the pipeline
    # fast. If NLP enrichment doesn't finish in time, nlp_data = None and the
    # rules engine proceeds without it (it handles None safely).
    nlp_data = None
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as _pool:
            _future = _pool.submit(enrich_title, title)
            try:
                nlp_data = _future.result(timeout=0.05)  # 50ms hard cap
                detected_language = nlp_data.get("language", detected_language)
            except concurrent.futures.TimeoutError:
                pass  # NLP took too long — skip enrichment, keep fast path
    except Exception as e:
        print(f"[PRAMANIKA] NLP enrichment warning: {e}")


    # ── L2: Retrieval ─────────────────────────────────────────
    candidates = retriever.retrieve(title, top_k=50)

    # ── L3: Multi-Layer Similarity ────────────────────────────
    # Get active policy for weights (cached, no DB hit)
    policy = get_cached_policy(db)
    weights = None
    if policy:
        weights = {
            "string": policy.string_weight,
            "phonetic": policy.phonetic_weight,
            "semantic": policy.semantic_weight,
            "structural": policy.structural_weight,
            "cross_language": max(0, 1.0 - (policy.string_weight + policy.phonetic_weight
                                     + policy.semantic_weight + policy.structural_weight)),
        }

    # Pre-compute semantic similarity in batch to save 30+ seconds
    from core.similarity import batch_semantic_similarity
    candidate_norms = [normalize_for_comparison(c["normalized"]) for c in candidates]
    semantic_scores = batch_semantic_similarity(comparison_form, candidate_norms)

    similarity_results = []
    for i, candidate in enumerate(candidates):
        scores = compute_multi_layer_similarity(
            comparison_form,
            normalize_for_comparison(candidate["normalized"]),
            title,
            candidate["title"],
            weights,
            precomputed_semantic=semantic_scores[i]
        )
        scores["candidate_id"] = candidate["id"]
        scores["candidate_title"] = candidate["title"]
        scores["candidate_normalized"] = candidate["normalized"]
        similarity_results.append(scores)

    # Sort by combined score
    similarity_results.sort(key=lambda x: x["combined_score"], reverse=True)

    # ── L4: PRGI Rule Engine (18 official guidelines) ─────────
    rule_results = run_all_rules(
        title=title,
        normalized_title=normalized,
        applicant_name=applicant_name,
        state=state,
        nlp_enrichment=nlp_data,  # Pass NER + POS data for dynamic detection
    )

    # Check periodicity keyword presence
    has_periodicity = any(
        r.get("rule_id") in ("PERIO_EMBED", "PRGI_R08_REDUNDANT")
        for r in rule_results.get("triggered", [])
    )

    # ── L5: Feature Aggregation ───────────────────────────────
    features = aggregate_features(
        similarity_results, rule_results,
        detected_language, has_periodicity,
    )

    # ── L6: ML Inference ──────────────────────────────────────
    model_output = model.predict(features)

    # ── L7-L8: Decision + Risk ────────────────────────────────
    primary_conflict = None
    if similarity_results:
        top = similarity_results[0]
        primary_conflict = {
            "id": top["candidate_id"],
            "title": top["candidate_title"],
            "score": top["combined_score"],
        }

    decision = make_decision(
        features, model_output, rule_results,
        similarity_results, policy, primary_conflict,
    )

    processing_time = int((time.time() - start_time) * 1000)

    def save_to_db(
        app_title, norm_title, app_name, lang, perio, st, uid, dec, features,
        sim_res, rule_res, primary_con, process_time
    ):
        # Create a new session specifically for the background thread
        from db.database import SessionLocal
        bg_db = SessionLocal()
        try:
            # ── Persist: Application + Evaluation ─────────────────────
            application = Application(
                submitted_title=app_title,
                normalized_title=norm_title,
                applicant_name=app_name,
                language=lang,
                periodicity=perio,
                state=st,
                submitted_by=uid,
                status="evaluated",
            )
            bg_db.add(application)
            bg_db.flush()

            evaluation = EvaluationResult(
                application_id=application.id,
                decision=dec["decision"],
                probability=dec["probability"],
                risk_band=dec["risk_band"],
                confidence_band=dec["confidence_band"],
                uncertainty_lower=dec["uncertainty_lower"],
                uncertainty_upper=dec["uncertainty_upper"],
                primary_conflict_title=primary_con["title"] if primary_con else None,
                primary_conflict_score=primary_con["score"] if primary_con else None,
                feature_vector=features,
                max_similarity=features["max_similarity"],
                avg_similarity=features["avg_similarity"],
                conflict_density=features["conflict_density"],
                explanation_trace=dec["explanation_trace"],
                rule_triggers=rule_res.get("triggered", []),
                model_version=dec["model_version"],
                policy_version=dec["policy_version"],
                normalization_output=norm_title,
                processing_time_ms=process_time,
            )
            bg_db.add(evaluation)
            bg_db.flush()

            # Store similarity details for top candidates
            for sim_result in sim_res[:20]:
                detail = SimilarityDetail(
                    evaluation_id=evaluation.id,
                    registered_title_id=sim_result["candidate_id"],
                    string_similarity=sim_result["string_similarity"],
                    phonetic_similarity=sim_result["phonetic_similarity"],
                    semantic_similarity=sim_result["semantic_similarity"],
                    structural_similarity=sim_result["structural_similarity"],
                    cross_language_similarity=sim_result.get("cross_language_similarity", 0),
                    combined_score=sim_result["combined_score"],
                    registered_title_text=sim_result["candidate_title"],
                )
                bg_db.add(detail)

            bg_db.commit()
            
            # Note: Audit event is handled differently now, but keeping data intact
        except Exception as e:
            print(f"[BACKGROUND TASK ERROR] Failed to save evaluation: {e}")
            bg_db.rollback()
        finally:
            bg_db.close()

    # Offload the heavy synchronous SQLite writes to FastAPI background worker thread
    background_tasks.add_task(
        save_to_db,
        title, normalized, applicant_name, detected_language, periodicity, state, user_id,
        decision, features, similarity_results, rule_results, primary_conflict, processing_time
    )

    # ── Req 5b: Track submitted application in live index ───────────────
    # Add this title to the retriever so future requests in the same session
    # compare against it (prevents identical re-submissions or slight variations).
    try:
        retriever.add_title({
            "id": -1,  # Sentinel ID for pending-DB submissions
            "title": title,
            "normalized": normalized,
            "language": detected_language,
            "periodicity": periodicity or "",
            "state": state or "",
        })
    except Exception as e:
        print(f"[PRAMANIKA] Live index update warning: {e}")

    # ── Build response ────────────────────────────────────────
    # We return dummy IDs (-1) since actual DB insertion is running securely in background.
    # The frontend primarily cares about the algorithmic risk/confidence mapping.
    return {
        "application_id": -1,
        "evaluation_id": -1,
        "submitted_title": title,
        "normalized_title": normalized,
        "detected_language": detected_language,
        **decision,
        "primary_conflict": primary_conflict,
        "top_conflicts": [
            {
                "title": s["candidate_title"],
                "combined_score": s["combined_score"],
                "string_similarity": s["string_similarity"],
                "phonetic_similarity": s["phonetic_similarity"],
                "semantic_similarity": s["semantic_similarity"],
                "structural_similarity": s["structural_similarity"],
            }
            for s in similarity_results[:10]
        ],
        "rule_summary": {
            "total_rules": rule_results["total_rules"],
            "triggered_count": rule_results["triggered_count"],
            "max_severity": rule_results["max_severity"],
            "is_auto_reject": rule_results.get("is_auto_reject", False),
            "prgi_rules_checked": rule_results.get("prgi_rules_checked", []),
            "triggered": [
                {
                    "rule": r["rule"],
                    "severity": r["severity"],
                    "message": r.get("message"),
                    "prgi_rule": r.get("prgi_rule"),
                }
                for r in rule_results.get("triggered", [])
            ],
        },
        "features": features,
        "processing_time_ms": processing_time,
    }
