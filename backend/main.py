"""
PRAMANIKA — FastAPI Application Entry Point
Production-grade regulatory decision support platform.
"""
import sys
import os

# Ensure the backend directory is in the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db.database import init_db, SessionLocal
from db.seed import seed_database
from core.retrieval import get_retriever
from api.auth import router as auth_router
from api.evaluate import router as evaluate_router
from api.routes import (
    history_router,
    admin_router,
    audit_router,
    overrides_router,
    monitoring_router,
)
from api.analytics import router as analytics_router
from api.application import router as application_router
from core.similarity import get_semantic_model
from core.pipeline import evaluate_title

# ══════════════════════════════════════════════════════════════
# APP INITIALIZATION
# ══════════════════════════════════════════════════════════════
app = FastAPI(
    title="PRAMANIKA",
    description=(
        "Publication Title Verification System — "
        "A policy-versioned, fairness-audited, density-aware, "
        "human-correctable, probabilistically calibrated regulatory "
        "decision intelligence platform."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ══════════════════════════════════════════════════════════════
# REGISTER ROUTERS
# ══════════════════════════════════════════════════════════════
app.include_router(auth_router)
app.include_router(evaluate_router)
app.include_router(history_router)
app.include_router(admin_router)
app.include_router(audit_router)
app.include_router(overrides_router)
app.include_router(monitoring_router)
app.include_router(analytics_router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(application_router, prefix="/api/applications", tags=["Applications"])


# ══════════════════════════════════════════════════════════════
# STARTUP EVENT
# ══════════════════════════════════════════════════════════════
@app.on_event("startup")
async def startup():
    """Initialize database, seed data, and load title index."""
    # Create tables
    init_db()

    # Seed data
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    # Load title retrieval index
    db = SessionLocal()
    try:
        retriever = get_retriever()
        retriever.load_titles(db)
        print(f"[PRAMANIKA] Loaded {retriever.title_count} titles into index")
        
        print("[PRAMANIKA] Pre-loading Semantic LLM into memory...")
        from core.similarity import get_semantic_model, prime_embedding_cache
        get_semantic_model()
        
        print("[PRAMANIKA] Priming Embedding Cache... (This takes a few seconds but makes API instant)")
        if retriever._normalized:
            prime_embedding_cache(retriever._normalized)
        
        print("[PRAMANIKA] Running Warmup Evaluation to cache C++ execution graphs...")
        try:
            evaluate_title("Warmup Run", db, background_tasks=type('obj', (object,), {'add_task': lambda self, f, *args, **kwargs: None})())
            print("[PRAMANIKA] Pipeline warmed up successfully.")
        except Exception as e:
            print(f"[PRAMANIKA] Warmup warning: {e}")

        print("[PRAMANIKA] Pre-loading NLP Enrichment Layer (spaCy + Lingua)...")
        try:
            from core.nlp_enrichment import _get_spacy, _get_lingua, enrich_title
            _get_lingua()     # Load lingua language detector
            _get_spacy()      # Load spaCy model
            enrich_title("Warmup", run_ner=True, run_pos=True)  # Pre-warm all sub-models
            print("[PRAMANIKA] NLP Enrichment Layer ready.")
        except Exception as e:
            print(f"[PRAMANIKA] NLP enrichment warmup warning (non-critical): {e}")
    finally:
        db.close()

    print("[PRAMANIKA] System ready")


# ══════════════════════════════════════════════════════════════
# ROOT
# ══════════════════════════════════════════════════════════════
@app.get("/")
async def root():
    return {
        "system": "PRAMANIKA",
        "description": "Publication Title Verification System",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "operational",
    }
