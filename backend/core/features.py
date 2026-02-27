"""
PRAMANIKA — Layer 5: Feature Aggregation
Aggregates all similarity scores, rule outputs, and metadata
into a structured ML feature vector.
"""
import math
import numpy as np
from typing import Optional

from core.similarity import compute_conflict_density, compute_conflict_entropy


# Feature names (must match model training schema)
FEATURE_NAMES = [
    "max_similarity",
    "avg_similarity",
    "conflict_density",
    "phonetic_peak",
    "semantic_peak",
    "structural_peak",
    "rule_flag_count",
    "language_flag",
    "periodicity_flag",
    "conflict_entropy",
]


def aggregate_features(
    similarity_results: list[dict],
    rule_results: dict,
    language: str = "english",
    has_periodicity: bool = False,
) -> dict:
    """
    Build the complete feature vector from similarity and rule outputs.

    Args:
        similarity_results: List of per-candidate similarity score dicts.
        rule_results: Output from run_all_rules().
        language: Detected language of submitted title.
        has_periodicity: Whether periodicity keyword detected.

    Returns:
        Dictionary with feature names and values.
    """
    if not similarity_results:
        return {name: 0.0 for name in FEATURE_NAMES}

    # Extract individual score arrays
    combined_scores = [r["combined_score"] for r in similarity_results]
    phonetic_scores = [r["phonetic_similarity"] for r in similarity_results]
    semantic_scores = [r["semantic_similarity"] for r in similarity_results]
    structural_scores = [r["structural_similarity"] for r in similarity_results]

    # Core aggregation
    max_similarity = max(combined_scores) if combined_scores else 0.0
    avg_similarity = sum(combined_scores) / len(combined_scores) if combined_scores else 0.0

    # Peaks per dimension
    phonetic_peak = max(phonetic_scores) if phonetic_scores else 0.0
    semantic_peak = max(semantic_scores) if semantic_scores else 0.0
    structural_peak = max(structural_scores) if structural_scores else 0.0

    # Conflict density and entropy
    conflict_density = compute_conflict_density(combined_scores)
    conflict_entropy = compute_conflict_entropy(combined_scores)

    # Rule flags
    rule_flag_count = rule_results.get("triggered_count", 0) / max(rule_results.get("total_rules", 1), 1)

    # Language flag (non-English = 1, otherwise 0)
    language_flag = 0.0 if language == "english" else 1.0

    # Periodicity flag
    periodicity_flag = 1.0 if has_periodicity else 0.0

    features = {
        "max_similarity": round(max_similarity, 6),
        "avg_similarity": round(avg_similarity, 6),
        "conflict_density": round(conflict_density, 6),
        "phonetic_peak": round(phonetic_peak, 6),
        "semantic_peak": round(semantic_peak, 6),
        "structural_peak": round(structural_peak, 6),
        "rule_flag_count": round(rule_flag_count, 6),
        "language_flag": language_flag,
        "periodicity_flag": periodicity_flag,
        "conflict_entropy": round(conflict_entropy, 6),
    }

    return features


def features_to_vector(features: dict) -> np.ndarray:
    """Convert feature dict to numpy array in canonical order."""
    return np.array([features.get(name, 0.0) for name in FEATURE_NAMES], dtype=np.float64)


def features_to_dict(vector: np.ndarray) -> dict:
    """Convert numpy vector back to named dict."""
    return {name: round(float(val), 6) for name, val in zip(FEATURE_NAMES, vector)}
