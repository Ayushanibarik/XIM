"""
PRAMANIKA Database Models
All SQLAlchemy ORM models — 12 core tables covering
registry, evaluations, policy, audit, fairness, and overrides.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, Boolean, DateTime,
    ForeignKey, JSON, Index
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


# ═══════════════════════════════════════════════════════════════
# 1. USERS — RBAC accounts
# ═══════════════════════════════════════════════════════════════
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="reviewer")  # reviewer|supervisor|admin|system
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    overrides = relationship("ReviewOverride", back_populates="reviewer")


# ═══════════════════════════════════════════════════════════════
# 2. REGISTERED TITLES — The 160k+ title registry
# ═══════════════════════════════════════════════════════════════
class RegisteredTitle(Base):
    __tablename__ = "registered_titles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), nullable=False)
    normalized_title = Column(String(500), nullable=False, index=True)
    language = Column(String(50), nullable=True)
    script_type = Column(String(50), nullable=True)
    periodicity = Column(String(50), nullable=True)
    registration_date = Column(DateTime, nullable=True)
    registration_number = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    title_status = Column(String(20), default="registered")  # registered|cancelled|defunct
    # Data quality fields
    normalization_confidence = Column(Float, default=1.0)
    duplicate_probability = Column(Float, default=0.0)
    embedding_reliability = Column(Float, default=1.0)
    quality_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_registered_titles_normalized", "normalized_title"),
    )


# ═══════════════════════════════════════════════════════════════
# 3. APPLICATIONS — Submitted evaluation requests
# ═══════════════════════════════════════════════════════════════
class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    submitted_title = Column(String(500), nullable=False)
    normalized_title = Column(String(500), nullable=False)
    applicant_name = Column(String(255), nullable=True)
    language = Column(String(50), nullable=True)
    periodicity = Column(String(50), nullable=True)
    state = Column(String(100), nullable=True)
    submitted_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(50), default="PENDING")  # PENDING, EVALUATED, CORRECTION_REQUIRED_5_DAY, REPLY_PENDING_10_DAY, APPROVED, REJECTED
    created_at = Column(DateTime, default=datetime.utcnow)

    evaluation = relationship("EvaluationResult", back_populates="application", uselist=False)
    overrides = relationship("ReviewOverride", back_populates="application")


# ═══════════════════════════════════════════════════════════════
# 4. EVALUATION RESULTS — Full decision artifacts
# ═══════════════════════════════════════════════════════════════
class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False, unique=True)

    # Decision output
    decision = Column(String(30), nullable=False)  # Safe|Moderate Risk|High Risk|Critical Conflict
    probability = Column(Float, nullable=False)
    risk_band = Column(String(30), nullable=False)
    confidence_band = Column(String(10), nullable=False)  # Low|Medium|High
    uncertainty_lower = Column(Float, nullable=True)
    uncertainty_upper = Column(Float, nullable=True)

    # Top conflict
    primary_conflict_title = Column(String(500), nullable=True)
    primary_conflict_score = Column(Float, nullable=True)

    # Feature vector (stored as JSON)
    feature_vector = Column(JSON, nullable=False)

    # Scores
    max_similarity = Column(Float, nullable=False)
    avg_similarity = Column(Float, nullable=True)
    conflict_density = Column(Float, nullable=True)

    # Explanation
    explanation_trace = Column(JSON, nullable=False)
    rule_triggers = Column(JSON, nullable=True)

    # Traceability
    model_version = Column(String(50), nullable=False)
    policy_version = Column(String(50), nullable=False)
    normalization_output = Column(String(500), nullable=False)

    # Processing
    processing_time_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    application = relationship("Application", back_populates="evaluation")
    similarity_details = relationship("SimilarityDetail", back_populates="evaluation")


# ═══════════════════════════════════════════════════════════════
# 5. SIMILARITY DETAILS — Per-candidate breakdown
# ═══════════════════════════════════════════════════════════════
class SimilarityDetail(Base):
    __tablename__ = "similarity_details"

    id = Column(Integer, primary_key=True, autoincrement=True)
    evaluation_id = Column(Integer, ForeignKey("evaluation_results.id"), nullable=False)
    registered_title_id = Column(Integer, ForeignKey("registered_titles.id"), nullable=False)

    # Multi-layer scores
    string_similarity = Column(Float, nullable=False)
    phonetic_similarity = Column(Float, nullable=False)
    semantic_similarity = Column(Float, nullable=False)
    structural_similarity = Column(Float, nullable=False)
    cross_language_similarity = Column(Float, nullable=True)
    combined_score = Column(Float, nullable=False)

    registered_title_text = Column(String(500), nullable=False)

    evaluation = relationship("EvaluationResult", back_populates="similarity_details")


# ═══════════════════════════════════════════════════════════════
# 6. DECISION POLICIES — Versioned thresholds with authority
# ═══════════════════════════════════════════════════════════════
class DecisionPolicy(Base):
    __tablename__ = "decision_policies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    policy_version = Column(String(50), unique=True, nullable=False)
    min_accept_probability = Column(Float, nullable=False, default=0.30)
    max_similarity_allowed = Column(Float, nullable=False, default=0.60)
    density_penalty_weight = Column(Float, nullable=False, default=1.0)
    semantic_weight = Column(Float, nullable=False, default=0.35)
    phonetic_weight = Column(Float, nullable=False, default=0.25)
    structural_weight = Column(Float, nullable=False, default=0.20)
    string_weight = Column(Float, nullable=False, default=0.20)
    effective_from = Column(DateTime, nullable=False)
    effective_to = Column(DateTime, nullable=True)
    approved_by = Column(String(255), nullable=False)
    approval_reference = Column(String(255), nullable=True)
    justification = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ═══════════════════════════════════════════════════════════════
# 7. REVIEW OVERRIDES — Human override events
# ═══════════════════════════════════════════════════════════════
class ReviewOverride(Base):
    __tablename__ = "review_overrides"

    id = Column(Integer, primary_key=True, autoincrement=True)
    application_id = Column(Integer, ForeignKey("applications.id"), nullable=False)
    model_decision = Column(String(30), nullable=False)
    model_probability = Column(Float, nullable=False)
    reviewer_decision = Column(String(30), nullable=False)
    override_reason_code = Column(String(100), nullable=False)
    override_notes = Column(Text, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    application = relationship("Application", back_populates="overrides")
    reviewer = relationship("User", back_populates="overrides")


# ═══════════════════════════════════════════════════════════════
# 8. AUDIT LOGS — Complete audit trail
# ═══════════════════════════════════════════════════════════════
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False)  # evaluation|override|policy_change|model_reload|login
    entity_type = Column(String(50), nullable=True)  # application|policy|model|user
    entity_id = Column(Integer, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_audit_logs_event_type", "event_type"),
        Index("ix_audit_logs_created_at", "created_at"),
    )


# ═══════════════════════════════════════════════════════════════
# 9. MODEL REGISTRY — ML model versions
# ═══════════════════════════════════════════════════════════════
class ModelRegistry(Base):
    __tablename__ = "model_registry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    version = Column(String(50), unique=True, nullable=False)
    model_hash = Column(String(64), nullable=False)
    model_path = Column(String(500), nullable=False)
    feature_schema = Column(JSON, nullable=False)
    training_data_version = Column(String(100), nullable=True)
    calibration_method = Column(String(50), nullable=False)
    metrics = Column(JSON, nullable=True)  # accuracy, precision, recall, calibration_error
    approved_by = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# ═══════════════════════════════════════════════════════════════
# 10. FAIRNESS REPORTS — Bias analytics snapshots
# ═══════════════════════════════════════════════════════════════
class FairnessReport(Base):
    __tablename__ = "fairness_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_period = Column(String(20), nullable=False)  # e.g., "2025-01"
    language = Column(String(50), nullable=False)
    total_evaluations = Column(Integer, nullable=False)
    approval_rate = Column(Float, nullable=False)
    false_rejection_rate = Column(Float, nullable=True)
    calibration_error = Column(Float, nullable=True)
    mean_similarity = Column(Float, nullable=True)
    alert_triggered = Column(Boolean, default=False)
    alert_details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


# ═══════════════════════════════════════════════════════════════
# 11. DATA QUALITY SCORES — Per-title registry quality
# ═══════════════════════════════════════════════════════════════
class DataQualityScore(Base):
    __tablename__ = "data_quality_scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    registered_title_id = Column(Integer, ForeignKey("registered_titles.id"), nullable=False, unique=True)
    normalization_confidence = Column(Float, nullable=False)
    duplicate_probability = Column(Float, nullable=False)
    embedding_reliability = Column(Float, nullable=False)
    duplicate_group_id = Column(Integer, nullable=True)
    resolution_status = Column(String(20), default="unresolved")  # unresolved|resolved|flagged
    overall_quality = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# ═══════════════════════════════════════════════════════════════
# 12. POLICY EXCEPTIONS — Grandfathered titles
# ═══════════════════════════════════════════════════════════════
class PolicyException(Base):
    __tablename__ = "policy_exceptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title_pattern = Column(String(500), nullable=False)
    exception_type = Column(String(50), nullable=False)  # grandfathered|exempted|special_approval
    reason = Column(Text, nullable=False)
    approved_by = Column(String(255), nullable=False)
    effective_from = Column(DateTime, nullable=False)
    effective_to = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
