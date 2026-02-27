"""
PRAMANIKA — Layer 2: Multi-Stage Retrieval
Stage 1: Fast trigram lexical filter
Stage 2: TF-IDF vector similarity (top-K)
Stage 3: Shortlist for deep multi-layer scoring
"""
import math
from typing import Optional
from collections import Counter

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from db.models import RegisteredTitle
from core.normalizer import normalize_title, normalize_for_comparison


class TitleRetriever:
    """
    Multi-stage retrieval engine.
    Maintains an in-memory index of registered titles for fast lookup.
    """

    def __init__(self):
        self._titles: list[dict] = []
        self._normalized: list[str] = []
        self._tfidf_vectorizer: Optional[TfidfVectorizer] = None
        self._tfidf_matrix = None
        self._is_loaded = False
        self._matrix_dirty = False  # True when _normalized has new entries not yet in matrix

    def load_titles(self, db: Session):
        """Load all registered titles from the database into memory."""
        records = db.query(RegisteredTitle).all()
        self._titles = []
        self._normalized = []

        for r in records:
            self._titles.append({
                "id": r.id,
                "title": r.title,
                "normalized": r.normalized_title,
                "language": r.language,
                "periodicity": r.periodicity,
                "state": r.state,
            })
            self._normalized.append(r.normalized_title)

        # Build TF-IDF index
        if self._normalized:
            self._tfidf_vectorizer = TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(2, 4),
                max_features=50000,
            )
            self._tfidf_matrix = self._tfidf_vectorizer.fit_transform(self._normalized)

        self._is_loaded = True

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    @property
    def title_count(self) -> int:
        return len(self._titles)



    # ─────────────── Stage 2: TF-IDF Vector Similarity ────────
    def _tfidf_rank(self, query_normalized: str, candidate_indices: list[int], top_k: int = 50) -> list[int]:
        """Rank candidates by TF-IDF cosine similarity."""
        if self._tfidf_vectorizer is None or self._tfidf_matrix is None:
            return candidate_indices[:top_k]

        query_vec = self._tfidf_vectorizer.transform([query_normalized])

        if candidate_indices:
            candidate_matrix = self._tfidf_matrix[candidate_indices]
        else:
            candidate_matrix = self._tfidf_matrix
            candidate_indices = list(range(len(self._titles)))

        scores = cosine_similarity(query_vec, candidate_matrix).flatten()

        # Get top-K indices sorted by score
        if len(scores) <= top_k:
            ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        else:
            ranked = np.argsort(scores)[-top_k:][::-1].tolist()

        return [candidate_indices[i] for i in ranked]

    # ─────────────── Main Retrieval Pipeline ──────────────────
    def retrieve(self, title: str, top_k: int = 50, min_trigram_overlap: float = 0.3) -> list[dict]:
        """
        Full retrieval pipeline:
        Stage 1: TF-IDF vector similarity ranking (Fully optimized C++ Matrix Math)
        Returns list of candidate dicts with metadata.
        """
        if not self._is_loaded or not self._titles:
            return []

        # Lazily rebuild matrix if new titles were added since last retrieval
        if self._matrix_dirty and self._tfidf_vectorizer is not None:
            try:
                self._tfidf_matrix = self._tfidf_vectorizer.transform(self._normalized)
            except Exception:
                self._tfidf_matrix = self._tfidf_vectorizer.fit_transform(self._normalized)
            self._matrix_dirty = False

        query_normalized = normalize_for_comparison(title)

        # Stage 1: TF-IDF vector similarity ranking
        top_indices = self._tfidf_rank(query_normalized, [], top_k)

        # Return shortlisted candidates
        return [self._titles[i] for i in top_indices]

    # ─────────────── Live Application Tracking ────────────────
    def add_title(self, title_dict: dict):
        """
        Add a newly submitted title to the in-memory index at runtime.
        The TF-IDF matrix is NOT rebuilt immediately — it is lazily rebuilt
        on the next retrieve() call. This keeps add_title O(1) on the hot path.
        """
        if not title_dict.get("normalized"):
            return

        self._titles.append(title_dict)
        self._normalized.append(title_dict["normalized"])
        # Signal that the matrix needs a rebuild before next retrieval
        self._matrix_dirty = True


# ────────────────────── Module-level instance ─────────────────
_retriever = TitleRetriever()


def get_retriever() -> TitleRetriever:
    """Get the global retriever instance."""
    return _retriever
