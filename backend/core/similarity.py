"""
PRAMANIKA — Layer 3: Multi-Layer Similarity Engine
6 similarity dimensions:
  1. String similarity (Levenshtein, Jaro-Winkler, n-gram overlap)
  2. Phonetic similarity (Soundex, Metaphone)
  3. Semantic similarity (TF-IDF cosine)
  4. Structural similarity (token order, word-set overlap)
  5. Cross-language similarity (transliterated form matching)
  6. Conflict density (cumulative risk scoring)
"""
import math
from typing import Optional
from collections import Counter

import jellyfish
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from core.custom_phonetics import custom_indic_phonetic_similarity

from core.normalizer import (
    normalize_title, normalize_for_comparison, tokenize, detect_language_hint
)


# ══════════════════════════════════════════════════════════════
# 1. STRING SIMILARITY
# ══════════════════════════════════════════════════════════════
def string_similarity(a: str, b: str) -> float:
    """
    Composite string similarity using multiple metrics.
    Returns weighted average of Levenshtein ratio, Jaro-Winkler, and token sort ratio.
    """
    if not a or not b:
        return 0.0

    # Levenshtein ratio (0-1)
    lev_ratio = 1.0 - (Levenshtein.distance(a, b) / max(len(a), len(b), 1))

    # Jaro-Winkler (0-1)
    jw = jellyfish.jaro_winkler_similarity(a, b)

    # RapidFuzz token sort ratio (0-100 → 0-1)
    token_sort = fuzz.token_sort_ratio(a, b) / 100.0

    # Weighted combination
    return 0.35 * lev_ratio + 0.35 * jw + 0.30 * token_sort


# ══════════════════════════════════════════════════════════════
# 2. PHONETIC SIMILARITY
# ══════════════════════════════════════════════════════════════
def phonetic_similarity(a: str, b: str) -> float:
    """
    Compare phonetic encodings using our highly-specialized Indic Phonetic Algorithm.
    (Replaces generic English Soundex/Metaphone with robust Romanized Indian rules).
    """
    return custom_indic_phonetic_similarity(a, b)


# ══════════════════════════════════════════════════════════════
# 3. SEMANTIC SIMILARITY
# ══════════════════════════════════════════════════════════════
_semantic_model = None

def get_semantic_model():
    """Lazily load the custom fine-tuned sentence transformer model exclusively."""
    global _semantic_model
    if _semantic_model is None:
        try:
            from sentence_transformers import SentenceTransformer
            import warnings
            from config import MODEL_DIR
            import os
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                custom_model_path = str(MODEL_DIR / "custom_semantic_model")
                if os.path.exists(custom_model_path):
                    _semantic_model = SentenceTransformer(custom_model_path)
                else:
                    raise RuntimeError("CRITICAL: Custom Semantic LLM model not found!")
        except Exception as e:
            print(f"Error loading Semantic Model: {e}")
            raise
    return _semantic_model

def _ngram_set(text: str, n: int = 3) -> set[str]:
    """Generate character n-grams."""
    return {text[i:i + n] for i in range(max(len(text) - n + 1, 0))}


# ══════════════════════════════════════════════════════════════
# EMBEDDING CACHE — pre-computed per-title embeddings
# ══════════════════════════════════════════════════════════════
# Maps normalized title string → its embedding vector.
# Populated on first use and updated incrementally.
# This means encoding 50 candidates costs 0ms after the first request.
_embedding_cache: dict = {}


def get_cached_embedding(text: str):
    """Return cached embedding for text, computing it on first access."""
    key = text.lower()
    if key not in _embedding_cache:
        model = get_semantic_model()
        _embedding_cache[key] = model.encode([key])[0]
    return _embedding_cache[key]


def prime_embedding_cache(texts: list[str]):
    """
    Pre-compute embeddings for a batch of texts (call at startup).
    After this runs, all 50-candidate lookups hit the cache instantly.
    """
    model = get_semantic_model()
    from sklearn.metrics.pairwise import cosine_similarity as _cs
    import numpy as np

    uncached = [t.lower() for t in texts if t.lower() not in _embedding_cache]
    if uncached:
        embeddings = model.encode(uncached, batch_size=128, show_progress_bar=False)
        for text, emb in zip(uncached, embeddings):
            _embedding_cache[text] = emb
    print(f"[PRAMANIKA] Embedding cache: {len(_embedding_cache)} titles ready.")


def batch_semantic_similarity(query: str, candidates: list[str]) -> list[float]:
    """
    Batch compute semantic similarities using the embedding cache.
    Candidate embeddings are cached — only the query is encoded per-request.
    This reduces encoding from N+1 calls to exactly 1 call per request.
    """
    if not query or not candidates:
        return [0.0] * len(candidates)

    import numpy as np
    from sklearn.metrics.pairwise import cosine_similarity

    # Only encode the query — candidates hit the cache
    model = get_semantic_model()
    query_key = query.lower()
    emb_q = model.encode([query_key])

    # Retrieve candidate embeddings from cache (or compute if new)
    emb_c = []
    uncached_indices = []
    uncached_texts = []
    placeholder = [None] * len(candidates)

    for i, c in enumerate(candidates):
        key = c.lower()
        if key in _embedding_cache:
            placeholder[i] = _embedding_cache[key]
        else:
            uncached_indices.append(i)
            uncached_texts.append(key)

    # Batch encode any cache misses
    if uncached_texts:
        new_embs = model.encode(uncached_texts, batch_size=128, show_progress_bar=False)
        for idx, key, emb in zip(uncached_indices, uncached_texts, new_embs):
            _embedding_cache[key] = emb
            placeholder[idx] = emb

    emb_c = np.array(placeholder)
    sims = cosine_similarity(emb_q, emb_c)[0]
    return [float(max(0.0, s)) for s in sims]


def semantic_similarity(a: str, b: str) -> float:
    """
    Semantic similarity using true neural embeddings (Sentence-Transformers).
    Catches thematic overlapping like 'Morning Herald' vs 'Dawn Dispatch'.
    """
    if not a or not b:
        return 0.0

    model = get_semantic_model()
    
    from sklearn.metrics.pairwise import cosine_similarity
    
    # Encode and calculate cosine similarity
    emb_a = model.encode([a.lower()])
    emb_b = model.encode([b.lower()])
    sim = cosine_similarity(emb_a, emb_b)[0][0]
    
    # Scale cosine [-1, 1] to [0, 1] loosely (in practice MiniLM is usually > 0)
    return float(max(0.0, sim))


# ══════════════════════════════════════════════════════════════
# 4. STRUCTURAL SIMILARITY
# ══════════════════════════════════════════════════════════════
def structural_similarity(a: str, b: str) -> float:
    """
    Compare token structure — word order, word-set overlap, length ratio.
    """
    tokens_a = a.split()
    tokens_b = b.split()

    if not tokens_a or not tokens_b:
        return 0.0

    set_a = set(tokens_a)
    set_b = set(tokens_b)

    # Word-set overlap (Jaccard)
    word_overlap = len(set_a & set_b) / max(len(set_a | set_b), 1)

    # Token order similarity (longest common subsequence ratio)
    lcs_len = _lcs_length(tokens_a, tokens_b)
    order_sim = lcs_len / max(len(tokens_a), len(tokens_b), 1)

    # Length ratio
    len_ratio = min(len(tokens_a), len(tokens_b)) / max(len(tokens_a), len(tokens_b), 1)

    return 0.45 * word_overlap + 0.35 * order_sim + 0.20 * len_ratio


def _lcs_length(a: list, b: list) -> int:
    """Compute length of longest common subsequence."""
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[m][n]


# ══════════════════════════════════════════════════════════════
# 5. CROSS-LANGUAGE SIMILARITY
# ══════════════════════════════════════════════════════════════

# Indic-to-English semantic bridge: common domain words in Indian languages
# mapped to their English meaning equivalents.
# Covers: time-of-day, periodicity, directional, and conceptual terms.
_INDIC_SYNONYM_BRIDGE = {
    # Periodicity
    "dainik": "daily",    "pratideen": "daily",  "pratidin": "daily",
    "roj": "daily",       "rozana": "daily",
    "saptahik": "weekly", "hafta": "weekly",
    "masik": "monthly",   "mahina": "monthly",
    "pakshik": "fortnightly",
    "varshik": "annual",  "salaana": "annual",
    # Time of day
    "sandhya": "evening", "sanjh": "evening", "shaam": "evening",
    "prabhat": "morning", "subah": "morning",  "pratah": "morning",
    "ushakal": "dawn",    "bhore": "dawn",
    "ratri": "night",     "raat": "night",
    "madhyan": "noon",    "dopahar": "noon",
    # Directions / places
    "bharat": "india",    "hindustan": "india",  "rashtra": "nation",
    "poorv": "east",      "paschim": "west",
    "uttar": "north",     "dakshin": "south",
    # Common publication words
    "samachar": "news",   "khabar": "news",    "vaarta": "news",
    "patrika": "journal", "patra": "letter",   "akhbar": "newspaper",
    "sandesh": "message", "vani": "voice",     "awaaz": "voice",
    "lok": "public",      "jan": "public",     "janata": "public",
    "rashtriya": "national", "rastriya": "national",
    "rajya": "state",     "desh": "country",
    "times": "times",     "express": "express", "herald": "herald",
    # Concept themes (morning publication)
    "udaya": "sunrise",   "uday": "sunrise",   "suryoday": "sunrise",
    "kiran": "ray",       "roshni": "light",
    "prakash": "light",   "roshan": "light",
    "kranti": "revolution", "andolan": "movement",
    "vijay": "victory",   "sakshar": "literate",
}


def _apply_indic_bridge(text: str) -> str:
    """
    Replace known Indic domain words with their English semantic equivalents.
    Enables cross-language meaning comparison (e.g., 'Pratidin Sandhya' -> 'daily evening').
    """
    tokens = text.lower().split()
    translated = [_INDIC_SYNONYM_BRIDGE.get(t, t) for t in tokens]
    return " ".join(translated)


def cross_language_similarity(a: str, b: str, a_original: str = "", b_original: str = "") -> float:
    """
    Compare titles across languages using:
    1. Base: string similarity on transliterated (normalized) forms.
    2. Semantic bridge: map Indic domain words to English equivalents,
       then compare again — catches 'Pratidin Sandhya' vs 'Daily Evening'.
    3. Language boost if originals are from different scripts.
    """
    # Step 1: Cross-script string similarity (already transliterated)
    base_sim = string_similarity(a, b)

    # Step 2: Translate-then-compare (Indic semantic bridge)
    a_translated = _apply_indic_bridge(a)
    b_translated = _apply_indic_bridge(b)
    translated_sim = string_similarity(a_translated, b_translated)

    # Take the maximum of raw vs translated comparison
    bridge_sim = max(base_sim, translated_sim)

    # Step 3: Language boost if originals have different scripts
    lang_a = detect_language_hint(a_original) if a_original else "english"
    lang_b = detect_language_hint(b_original) if b_original else "english"

    if lang_a != lang_b and lang_a != "unknown" and lang_b != "unknown":
        return min(bridge_sim * 1.15, 1.0)

    return bridge_sim


# ══════════════════════════════════════════════════════════════
# 6. CONFLICT DENSITY SCORING
# ══════════════════════════════════════════════════════════════
def compute_conflict_density(similarity_scores: list[float], threshold: float = 0.4) -> float:
    """
    Density-aware scoring: penalizes many moderate conflicts.
    density = mean(S) * log(1 + count(S))
    where S = set of scores above threshold.
    """
    above_threshold = [s for s in similarity_scores if s >= threshold]
    if not above_threshold:
        return 0.0

    mean_score = sum(above_threshold) / len(above_threshold)
    count_factor = math.log(1 + len(above_threshold))

    return mean_score * count_factor


def compute_conflict_entropy(similarity_scores: list[float], threshold: float = 0.3) -> float:
    """
    Entropy of similarity score distribution — measures diversity of conflict types.
    """
    above = [s for s in similarity_scores if s >= threshold]
    if len(above) < 2:
        return 0.0

    # Bin scores into buckets
    buckets = [0] * 5  # [0.3-0.4, 0.4-0.5, 0.5-0.6, 0.6-0.8, 0.8-1.0]
    for s in above:
        if s < 0.4:
            buckets[0] += 1
        elif s < 0.5:
            buckets[1] += 1
        elif s < 0.6:
            buckets[2] += 1
        elif s < 0.8:
            buckets[3] += 1
        else:
            buckets[4] += 1

    total = sum(buckets)
    if total == 0:
        return 0.0

    entropy = 0.0
    for count in buckets:
        if count > 0:
            p = count / total
            entropy -= p * math.log2(p)

    return entropy


# ══════════════════════════════════════════════════════════════
# COMBINED MULTI-LAYER SCORING
# ══════════════════════════════════════════════════════════════
def compute_multi_layer_similarity(
    query_normalized: str,
    candidate_normalized: str,
    query_original: str = "",
    candidate_original: str = "",
    weights: Optional[dict] = None,
    precomputed_semantic: Optional[float] = None,
) -> dict:
    """
    Compute all 5 similarity dimensions for a single pair.
    Returns individual scores and weighted combined score.
    """
    if weights is None:
        weights = {
            "string": 0.25,
            "phonetic": 0.20,
            "semantic": 0.25,
            "structural": 0.15,
            "cross_language": 0.15,
        }

    str_sim = string_similarity(query_normalized, candidate_normalized)
    phon_sim = phonetic_similarity(query_normalized, candidate_normalized)
    
    if precomputed_semantic is not None:
        sem_sim = precomputed_semantic
    else:
        sem_sim = semantic_similarity(query_normalized, candidate_normalized)
        
    struct_sim = structural_similarity(query_normalized, candidate_normalized)
    cross_sim = cross_language_similarity(
        query_normalized, candidate_normalized,
        query_original, candidate_original,
    )

    combined = (
        weights["string"] * str_sim
        + weights["phonetic"] * phon_sim
        + weights["semantic"] * sem_sim
        + weights["structural"] * struct_sim
        + weights["cross_language"] * cross_sim
    )

    return {
        "string_similarity": round(str_sim, 4),
        "phonetic_similarity": round(phon_sim, 4),
        "semantic_similarity": round(sem_sim, 4),
        "structural_similarity": round(struct_sim, 4),
        "cross_language_similarity": round(cross_sim, 4),
        "combined_score": round(combined, 4),
    }
