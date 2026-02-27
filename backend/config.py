"""
PRAMANIKA Configuration
All constants, thresholds, paths, and environment settings.
Aligned with PRGI (Press Registrar General of India) Guidelines
effective 01.07.2025 under PRP Act 2023.
"""
import os
from pathlib import Path

# ──────────────────────────── Paths ────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "pramanika.db"
MODEL_DIR = DATA_DIR / "models"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# ──────────────────────────── Database ─────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_PATH}")

# ──────────────────────────── JWT / Auth ───────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "pramanika-dev-secret-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480  # 8 hours — full working day

# ──────────────────────────── Roles ────────────────────────────
ROLES = {
    "reviewer": {
        "can_evaluate": True,
        "can_view_history": True,
        "can_override": False,
        "can_admin": False,
    },
    "supervisor": {
        "can_evaluate": True,
        "can_view_history": True,
        "can_override": True,
        "can_admin": False,
    },
    "admin": {
        "can_evaluate": True,
        "can_view_history": True,
        "can_override": True,
        "can_admin": True,
    },
    "system": {
        "can_evaluate": True,
        "can_view_history": False,
        "can_override": False,
        "can_admin": False,
    },
}

# ──────────────────────────── Similarity Thresholds ────────────
DEFAULT_SIMILARITY_THRESHOLD = 0.60
DEFAULT_HIGH_RISK_THRESHOLD = 0.80
DEFAULT_CRITICAL_THRESHOLD = 0.90
RETRIEVAL_TOP_K = 50
TRIGRAM_MIN_OVERLAP = 0.3

# ──────────────────────────── ML Model ─────────────────────────
MODEL_VERSION = "1.0.0"
CALIBRATION_METHOD = "sigmoid"  # Platt scaling

# ──────────────────────────── Risk Bands ───────────────────────
RISK_BANDS = {
    "safe": {"min": 0.0, "max": 0.30, "label": "Safe", "color": "#22c55e"},
    "moderate": {"min": 0.30, "max": 0.60, "label": "Moderate Risk", "color": "#f59e0b"},
    "high": {"min": 0.60, "max": 0.85, "label": "High Risk", "color": "#ef4444"},
    "critical": {"min": 0.85, "max": 1.0, "label": "Critical Conflict", "color": "#dc2626"},
}

# ──────────────────────────── Confidence Bands ─────────────────
CONFIDENCE_BANDS = {
    "high": {"max_variance": 0.04, "label": "High"},
    "medium": {"max_variance": 0.10, "label": "Medium"},
    "low": {"max_variance": 1.0, "label": "Low"},
}

# ══════════════════════════════════════════════════════════════
# PRGI OFFICIAL ADMISSIBILITY RULES (effective 01.07.2025)
# Ref: Section 5(3)(C) r/w Section 2(g) & 2(q) of PRP Act 2023
# ══════════════════════════════════════════════════════════════

# Rule 1: Generic / Root Words (cannot be broken down further)
GENERIC_ROOT_WORDS = [
    "manthan", "darpan", "inspire", "success", "khulasa", "rahasya",
    "katha", "herald", "malar", "mukhi", "nukkad", "mirror", "vision",
    "spark", "pulse", "voice", "dawn", "echo", "flash", "globe",
    "horizon", "insight", "beacon", "quest", "surge", "arena",
    "aaina", "jagran", "sandesh", "prabhat", "pragati", "chetna",
    "jagriti", "shakti", "yuva", "tarun", "jyoti", "deepak",
    "prerna", "umang", "rang", "swar", "dhara", "akash",
]

# Rule 3: Offensive / Negative connotation words
OFFENSIVE_WORDS = [
    "crime", "corruption", "scandal", "murder", "terror",
    "fraud", "scam", "rape", "obscene", "vulgar", "hate",
    "riot", "bomb", "attack", "kill", "blood", "drug",
]

# Rule 4: Pure abbreviation/numeral patterns handled in rule engine

# Rule 6: Common first names (owner/publisher name check)
COMMON_FIRST_NAMES = [
    "rajan", "deepak", "jitendra", "rahul", "suresh", "rajesh",
    "vivek", "amit", "priya", "sunita", "ramesh", "mukesh",
    "mohan", "gopal", "anand", "vinod", "manoj", "arun",
    "sanjay", "vijay", "ajay", "sunil", "anil", "rakesh",
    "rohit", "nitin", "sachin", "kapil", "ashok", "dinesh",
]

# Rule 7: Non-text characters (symbols, emojis, etc.)
PROHIBITED_CHARACTERS = set("+-*/=@#$%^&()[]{}|\\<>~`!;")

# Rule 8: Generic suffixes/prefixes that don't create distinct titles
GENERIC_SUFFIXES = [
    "times", "news", "khabar", "samachar", "express", "bulletin",
    "diary", "today", "aaj", "dainik", "daily", "weekly",
    "saptahik", "sandhya", "evening", "india", "national",
    "rashtriya", "wartha", "varta",
]

# Rule 10: Sovereignty / Security terms
SOVEREIGNTY_TERMS = [
    "sovereignty", "integrity of india", "security of state",
    "sedition", "secession", "separatist", "anti-national",
    "anti india", "insurgent", "militant",
]

# Rule 11: National symbols / Government association
NATIONAL_SYMBOLS = [
    "ashoka chakra", "satyameva jayate", "national emblem",
    "tricolour", "tiranga", "jana gana mana", "vande mataram",
    "national flag", "national anthem",
]

# Rule 12: Government orgs, regulatory agencies, international orgs
# (these are BANNED per PRGI Rule 12)
BANNED_WORDS = [
    "government", "sarkar", "sarkari", "official", "gazette",
    "supreme court", "high court", "parliament", "ministry",
    "national security", "reserve bank", "election commission",
    "police", "bureau", "investigation department", "vigilance",
    "cid", "cbi", "commission", "defence", "defense",
    "un", "who", "ilo", "unesco", "unicef",
]

# Rule 13: Foreign places (not matching publication place)
FOREIGN_PLACES = [
    "south africa", "canada", "new york", "london", "tokyo",
    "paris", "berlin", "sydney", "melbourne", "dubai",
    "singapore", "hong kong", "shanghai", "moscow", "beijing",
    "washington", "chicago", "los angeles", "san francisco",
    "toronto", "vancouver", "bangkok", "jakarta", "kuala lumpur",
    "seoul", "amsterdam", "rome", "madrid", "lisbon",
]

# Rule 14: National leaders
NATIONAL_LEADERS = [
    "mahatma gandhi", "gandhi", "nehru", "jawaharlal",
    "subhas bose", "netaji", "sardar patel", "ambedkar",
    "rajiv gandhi", "indira gandhi", "vajpayee", "modi",
    "sonia gandhi", "rahul gandhi",
]

# Rule 15: Satellite TV / FM Radio channel names
TV_CHANNEL_NAMES = [
    "news nation", "news time", "aajtak", "aaj tak",
    "akashvani", "akaashvani", "dabang news", "republic",
    "ndtv", "zee news", "india tv", "abp news",
    "times now", "news18", "cnbc", "cnn",
    "star news", "sahara news", "etv", "tv9",
]

# Rule 17: Non-periodical type words
NON_PERIODICAL_WORDS = [
    "advertisement", "classifieds", "tender", "calendar",
    "panchang", "matrimonial", "yellow pages", "white pages",
    "pink pages", "pamphlet", "brochure", "directory",
    "catalogue", "catalog",
]

# Combined sensitive phrases (Rules 10, 11, 12)
SENSITIVE_PHRASES = [
    "investigation bureau", "intelligence agency",
    "national defense", "armed forces",
    "nuclear", "classified",
    "central bureau", "enforcement directorate",
    "income tax department", "customs department",
    "immigration", "border security",
]

PERIODICITY_KEYWORDS = [
    "daily", "weekly", "fortnightly", "monthly",
    "quarterly", "annual", "yearly", "bi-weekly",
    "bi-monthly", "dainik", "saptahik", "pakshik",
    "masik", "varshik",
]

# ──────────────────────────── Title Status Categories ──────────
TITLE_STATUSES = ["registered", "cancelled", "defunct"]

# ──────────────────────────── Registration Workflow ────────────
REGISTRATION_FEE_INR = 1000
CORRECTION_WINDOW_DAYS = 5
REPLY_WINDOW_DAYS = 10

# ──────────────────────────── Rate Limiting ────────────────────
RATE_LIMIT_EVALUATIONS_PER_MINUTE = 30
RATE_LIMIT_API_PER_MINUTE = 100

# ──────────────────────────── Fairness ─────────────────────────
FAIRNESS_APPROVAL_RATE_THRESHOLD = 0.10
FAIRNESS_CALIBRATION_ERROR_THRESHOLD = 0.05
FAIRNESS_FALSE_REJECTION_GAP = 0.08

# ──────────────────────────── Legal ────────────────────────────
LEGAL_DISCLAIMER = (
    "This system provides analytical decision support under the "
    "Press and Registration of Periodicals Act, 2023. "
    "Final determination remains with the Press Registrar General of India."
)

CONTROLLED_VOCABULARY = {
    "violation": "conflict",
    "duplicate": "similarity detected",
    "rejected": "review recommended",
    "outcome prediction": "probability estimate",
    "approved": "low conflict likelihood",
}

# ──────────────────────────── Override Reasons ─────────────────
OVERRIDE_REASON_CODES = [
    "contextual_meaning_acceptable",
    "cultural_nuance_misinterpreted",
    "policy_exception_applied",
    "similarity_overestimated",
    "rule_false_trigger",
    "historical_precedent",
    "regional_language_variation",
    "different_subject_domain",
    "owner_authorized_channel_title",
    "political_party_authorized",
]
