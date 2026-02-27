"""
PRAMANIKA — Layer 1: Input Normalization
Unicode canonicalization, transliteration, token standardization,
homoglyph detection, and adversarial character filtering.
"""
import re
import unicodedata
from typing import Optional

from unidecode import unidecode


# ────────────────────── Homoglyph Map ─────────────────────────
# Common characters used to visually mimic Latin letters
HOMOGLYPH_MAP = {
    "\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0415": "E",
    "\u041d": "H", "\u041a": "K", "\u041c": "M", "\u041e": "O",
    "\u0420": "P", "\u0422": "T", "\u0425": "X",
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0443": "y", "\u0445": "x",
    "\u0049\u0307": "i",  # Turkish İ
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
    "\u2014": "-", "\u2015": "-",
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u00a0": " ",  # non-breaking space
    "\u200b": "",   # zero-width space
    "\u200c": "",   # ZWNJ
    "\u200d": "",   # ZWJ
    "\ufeff": "",   # BOM
}


def _replace_homoglyphs(text: str) -> str:
    """Replace visually deceptive characters with their standard equivalents."""
    for glyph, replacement in HOMOGLYPH_MAP.items():
        text = text.replace(glyph, replacement)
    return text


def _unicode_normalize(text: str) -> str:
    """Apply NFC normalization then NFKD for compatibility decomposition."""
    text = unicodedata.normalize("NFC", text)
    text = unicodedata.normalize("NFKD", text)
    # Remove combining marks (accents) for canonical comparison
    text = "".join(
        ch for ch in text
        if unicodedata.category(ch) != "Mn"
    )
    return text


def _strip_invisible(text: str) -> str:
    """Remove zero-width and invisible Unicode characters."""
    # Remove control characters except basic whitespace
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)


def _transliterate(text: str) -> str:
    """Convert non-Latin scripts to approximate Latin representation."""
    return unidecode(text)


def _standardize_tokens(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = text.lower()
    # Keep alphanumeric and spaces
    text = re.sub(r"[^\w\s]", " ", text)
    # Collapse multiple spaces
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _remove_common_prefixes(text: str) -> str:
    """Remove common publication prefixes for comparison."""
    prefixes = [
        "the ", "a ", "an ",
        "shri ", "sri ", "smt ",
        "daily ", "weekly ", "monthly ",
    ]
    lower = text.lower()
    for prefix in prefixes:
        if lower.startswith(prefix):
            text = text[len(prefix):]
            break
    return text


def normalize_title(title: str) -> str:
    """
    Full normalization pipeline for a publication title.
    Steps:
      1. Strip invisible characters
      2. Replace homoglyphs
      3. Unicode normalization (NFC → NFKD, strip combining marks)
      4. Transliterate to Latin
      5. Standardize tokens (lowercase, strip punctuation, collapse spaces)
    """
    if not title or not title.strip():
        return ""

    text = title.strip()
    text = _strip_invisible(text)
    text = _replace_homoglyphs(text)
    text = _unicode_normalize(text)
    text = _transliterate(text)
    text = _standardize_tokens(text)
    return text


def normalize_for_comparison(title: str) -> str:
    """
    Aggressive normalization for similarity comparison.
    Includes prefix removal on top of standard normalization.
    """
    normalized = normalize_title(title)
    return _remove_common_prefixes(normalized)


def detect_script(text: str) -> str:
    """Detect the primary script used in the text."""
    script_counts = {}
    for ch in text:
        try:
            script = unicodedata.name(ch, "").split()[0]
            script_counts[script] = script_counts.get(script, 0) + 1
        except (ValueError, IndexError):
            pass

    if not script_counts:
        return "Unknown"

    # Map Unicode block names to readable script names
    script_map = {
        "DEVANAGARI": "Devanagari",
        "BENGALI": "Bengali",
        "GUJARATI": "Gujarati",
        "GURMUKHI": "Gurmukhi",
        "KANNADA": "Kannada",
        "MALAYALAM": "Malayalam",
        "ORIYA": "Oriya",
        "TAMIL": "Tamil",
        "TELUGU": "Telugu",
        "LATIN": "Latin",
        "ARABIC": "Arabic",
    }

    top_script = max(script_counts, key=script_counts.get)
    return script_map.get(top_script, top_script)


def detect_language_hint(text: str) -> str:
    """
    Fast script-based language hint detection.

    This is intentionally lightweight — it uses only Unicode script analysis,
    not heavy NLP models. The full pipeline obtains precise language detection
    via enrich_title() (which uses Lingua) and overwrites this value.
    Calling Lingua here would duplicate an expensive model inference that the
    pipeline already performs, adding ~200ms per request for no benefit.
    """
    script = detect_script(text)
    if script == "Latin":
        return "english"
    script_to_lang = {
        "Devanagari": "hindi",
        "Bengali": "bengali",
        "Gujarati": "gujarati",
        "Gurmukhi": "punjabi",
        "Kannada": "kannada",
        "Malayalam": "malayalam",
        "Oriya": "odia",
        "Tamil": "tamil",
        "Telugu": "telugu",
        "Arabic": "urdu",
    }
    return script_to_lang.get(script, "english")


def tokenize(text: str) -> list[str]:
    """Split normalized text into meaningful tokens."""
    normalized = normalize_title(text)
    return [t for t in normalized.split() if len(t) > 1]
