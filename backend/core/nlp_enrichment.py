"""
PRAMANIKA — NLP Enrichment Layer
Provides three NLP capabilities that augment the core pipeline:

  1. Language Detection (langdetect + lingua fallback)
     Replaces script-only detection with proper language model.

  2. Named Entity Recognition — spaCy (en_core_web_sm)
     Detects PERSON, GPE (Geo-Political Entity), ORG entities.
     Used to dynamically flag:
       - Unknown person names (Rules 6/14)
       - Unknown foreign places (Rule 13)
       - Unknown org/agency names (Rule 12)

  3. POS Tagging — spaCy
     Classifies tokens by grammatical role.
     Used to detect when periodicity words like "Daily/Weekly" act
     as adjectives (marking Rule 8 violations) vs. part of a
     proper noun like "Daily Planet".
"""
import re
import sys
from functools import lru_cache
from typing import Optional

# ──────────────────────────────────────────────────────────────
# Lazy singletons for heavy models
# ──────────────────────────────────────────────────────────────
_spacy_nlp = None
_lingua_detector = None

# LRU cache decorator for the enrichment function.
# 512 entries covers typical session loads without unbounded memory growth.
_lru_cache_enrich = lru_cache(maxsize=512)


def _get_spacy():
    """Lazily load spaCy model."""
    global _spacy_nlp
    if _spacy_nlp is None:
        try:
            import spacy
            try:
                _spacy_nlp = spacy.load("en_core_web_sm")
            except OSError:
                # Model not downloaded — use blank English model as fallback
                print("[NLP] Warning: en_core_web_sm not found. Using blank model fallback.")
                _spacy_nlp = spacy.blank("en")
        except ImportError:
            print("[NLP] Warning: spaCy not installed. NER/POS disabled.")
            _spacy_nlp = None
    return _spacy_nlp


def _get_lingua():
    """Lazily load Lingua language detector."""
    global _lingua_detector
    if _lingua_detector is None:
        try:
            from lingua import Language, LanguageDetectorBuilder
            # Build with the Indian + English languages available in lingua v2.x
            languages_to_detect = []
            for lang_name in [
                "ENGLISH", "HINDI", "BENGALI", "GUJARATI",
                "MARATHI", "TAMIL", "TELUGU", "MALAYALAM", "URDU",
                "PUNJABI", "KANNADA", "ODIA",
            ]:
                try:
                    languages_to_detect.append(getattr(Language, lang_name))
                except AttributeError:
                    pass  # Skip if this version doesn't have it

            if len(languages_to_detect) < 2:
                # Fallback: just use all languages
                _lingua_detector = LanguageDetectorBuilder.from_all_languages().build()
            else:
                _lingua_detector = (
                    LanguageDetectorBuilder
                    .from_languages(*languages_to_detect)
                    .build()
                )
        except ImportError:
            print("[NLP] Warning: lingua-language-detector not installed.")
            _lingua_detector = None
    return _lingua_detector


# ──────────────────────────────────────────────────────────────
# 1. Language Detection
# ──────────────────────────────────────────────────────────────

# Lingua language code → readable name map
_LINGUA_LANG_MAP = {
    "ENGLISH": "english",
    "HINDI": "hindi",
    "BENGALI": "bengali",
    "GUJARATI": "gujarati",
    "PUNJABI": "punjabi",
    "MARATHI": "marathi",
    "TAMIL": "tamil",
    "TELUGU": "telugu",
    "KANNADA": "kannada",
    "MALAYALAM": "malayalam",
    "URDU": "urdu",
    "ODIA": "odia",
}


def detect_language_precise(text: str) -> str:
    """
    Precise language detection using Lingua (multi-language model).
    This works even on Romanized Hindi/regional text, unlike pure script detection.

    Falls back to langdetect, then to 'english' on failure.

    Returns:
        Language string: 'hindi', 'tamil', 'english', etc.
    """
    if not text or len(text.strip()) < 3:
        return "english"

    # Try Lingua first (most accurate for Indian languages)
    lingua = _get_lingua()
    if lingua:
        try:
            lang = lingua.detect_language_of(text)
            if lang:
                lang_name = lang.name  # e.g. "HINDI"
                return _LINGUA_LANG_MAP.get(lang_name, "english")
        except Exception:
            pass

    # Fallback: langdetect
    try:
        from langdetect import detect, DetectorFactory
        DetectorFactory.seed = 42  # Deterministic results
        code = detect(text)
        _LD_MAP = {
            "hi": "hindi", "bn": "bengali", "gu": "gujarati",
            "pa": "punjabi", "mr": "marathi", "ta": "tamil",
            "te": "telugu", "kn": "kannada", "ml": "malayalam",
            "ur": "urdu", "or": "odia", "en": "english",
        }
        return _LD_MAP.get(code, "english")
    except Exception:
        pass

    return "english"


# ──────────────────────────────────────────────────────────────
# 2. Named Entity Recognition (NER)
# ──────────────────────────────────────────────────────────────

# Known Indian cities/states — NER GPE that are VALID (not foreign)
_INDIAN_GPES = {
    "delhi", "mumbai", "kolkata", "chennai", "bengaluru", "bangalore",
    "hyderabad", "pune", "ahmedabad", "jaipur", "lucknow", "kanpur",
    "nagpur", "indore", "thane", "bhopal", "visakhapatnam", "pimpri",
    "patna", "vadodara", "agra", "ludhiana", "nashik", "faridabad",
    "meerut", "rajkot", "varanasi", "srinagar", "aurangabad", "amritsar",
    "ranchi", "howrah", "coimbatore", "vijayawada", "jodhpur", "madurai",
    "raipur", "kochi", "chandigarh", "guwahati", "thiruvananthapuram",
    "india", "bharat", "hindustan",
    # States
    "maharashtra", "gujarat", "rajasthan", "karnataka", "tamilnadu",
    "kerala", "andhra", "telangana", "punjab", "haryana", "bihar",
    "odisha", "jharkhand", "assam", "uttarakhand", "himachal",
    "manipur", "meghalaya", "mizoram", "nagaland", "sikkim", "tripura",
    "goa", "chhattisgarh", "madhya pradesh",
}


def extract_entities(text: str) -> dict:
    """
    Run spaCy NER on the title text.

    Returns a dict with:
      - persons: list of PERSON entity strings
      - locations: list of GPE entity strings
      - organizations: list of ORG entity strings
      - foreign_locations: GPEs NOT in the known Indian list
      - has_unknown_person: bool — person not caught by static lists
      - has_unknown_org: bool — org not caught by static lists
      - has_foreign_gpe: bool — foreign location detected
    """
    nlp = _get_spacy()
    if not nlp or not nlp.pipe_names:
        # Blank model or no NER pipeline — return empty
        return {
            "persons": [], "locations": [], "organizations": [],
            "foreign_locations": [], "has_unknown_person": False,
            "has_unknown_org": False, "has_foreign_gpe": False,
        }

    try:
        doc = nlp(text)
    except Exception:
        return {
            "persons": [], "locations": [], "organizations": [],
            "foreign_locations": [], "has_unknown_person": False,
            "has_unknown_org": False, "has_foreign_gpe": False,
        }

    persons = [ent.text for ent in doc.ents if ent.label_ == "PERSON"]
    locations = [ent.text for ent in doc.ents if ent.label_ in ("GPE", "LOC")]
    organizations = [ent.text for ent in doc.ents if ent.label_ == "ORG"]

    # Flag foreign GPEs (not in Indian locations list)
    foreign_locations = [
        loc for loc in locations
        if loc.lower().strip() not in _INDIAN_GPES
    ]

    return {
        "persons": persons,
        "locations": locations,
        "organizations": organizations,
        "foreign_locations": foreign_locations,
        "has_unknown_person": len(persons) > 0,
        "has_unknown_org": len(organizations) > 0,
        "has_foreign_gpe": len(foreign_locations) > 0,
    }


# ──────────────────────────────────────────────────────────────
# 3. POS Tagging
# ──────────────────────────────────────────────────────────────

# PRGI periodicity marker words
_PERIODICITY_ADJECTIVES = {
    "daily", "weekly", "monthly", "quarterly", "annual", "yearly",
    "fortnightly", "biweekly", "bimonthly", "hourly", "evening",
    "morning", "night", "noon",
    # Hindi periodicity
    "dainik", "saptahik", "masik", "pakshik", "sandhya",
}


def get_pos_tags(text: str) -> dict:
    """
    Run POS tagging on the title text.

    Returns:
      - tokens: list of {text, pos, tag} dicts
      - periodicity_as_adjective: bool — True if periodicity word used as ADJ/NOUN
      - has_only_adjectives: bool — title is mostly descriptive adjectives
      - adjective_tokens: list of adjective token strings
    """
    nlp = _get_spacy()
    if not nlp or not nlp.pipe_names:
        return {
            "tokens": [], "periodicity_as_adjective": False,
            "has_only_adjectives": False, "adjective_tokens": [],
        }

    try:
        doc = nlp(text)
    except Exception:
        return {
            "tokens": [], "periodicity_as_adjective": False,
            "has_only_adjectives": False, "adjective_tokens": [],
        }

    tokens = [
        {"text": token.text, "pos": token.pos_, "tag": token.tag_}
        for token in doc
        if not token.is_space
    ]

    # Detect if a periodicity word is used as an adjective
    periodicity_as_adj = any(
        token.text.lower() in _PERIODICITY_ADJECTIVES
        and token.pos_ in ("ADJ", "NOUN")
        for token in doc
    )

    # Check if title is almost entirely adjectives (low informativeness)
    content_tokens = [t for t in doc if not t.is_stop and not t.is_punct and not t.is_space]
    adj_tokens = [t.text for t in content_tokens if t.pos_ == "ADJ"]
    has_only_adjectives = (
        len(content_tokens) > 0
        and len(adj_tokens) / len(content_tokens) >= 0.75
    )

    return {
        "tokens": tokens,
        "periodicity_as_adjective": periodicity_as_adj,
        "has_only_adjectives": has_only_adjectives,
        "adjective_tokens": adj_tokens,
    }


# ──────────────────────────────────────────────────────────────
# 4. Combined Entry Point
# ──────────────────────────────────────────────────────────────

def enrich_title(title: str, run_ner: bool = True, run_pos: bool = True) -> dict:
    """
    Full NLP enrichment of a publication title.

    Runs language detection, NER, and POS tagging in one call.
    Results are LRU-cached by title string to avoid re-running expensive
    Lingua + spaCy models on repeated/warmup titles.

    Args:
        title: Raw submitted title string.
        run_ner: Whether to run NER (default True).
        run_pos: Whether to run POS tagging (default True).

    Returns:
        Enrichment dict with keys:
          - language (str)
          - entities (dict from extract_entities)
          - pos (dict from get_pos_tags)
    """
    return _cached_enrich(title, run_ner, run_pos)


@_lru_cache_enrich
def _cached_enrich(title: str, run_ner: bool = True, run_pos: bool = True) -> dict:
    """Internal cached implementation of enrich_title."""
    language = detect_language_precise(title)

    entities = extract_entities(title) if run_ner else {
        "persons": [], "locations": [], "organizations": [],
        "foreign_locations": [], "has_unknown_person": False,
        "has_unknown_org": False, "has_foreign_gpe": False,
    }

    pos = get_pos_tags(title) if run_pos else {
        "tokens": [], "periodicity_as_adjective": False,
        "has_only_adjectives": False, "adjective_tokens": [],
    }

    return {
        "language": language,
        "entities": entities,
        "pos": pos,
    }


def invalidate_enrich_cache():
    """Clear the enrich_title LRU cache (e.g. after model reload)."""
    _cached_enrich.cache_clear()
