"""
PRAMANIKA — Layer 4: Rule Engine
Implements all 18 official PRGI Admissibility Guidelines (effective 01.07.2025)
under Section 5(3)(C) r/w Section 2(g) & 2(q) of PRP Act 2023.
"""
import re
import unicodedata
from typing import List, Dict, Optional

from config import (
    GENERIC_ROOT_WORDS,
    OFFENSIVE_WORDS,
    COMMON_FIRST_NAMES,
    PROHIBITED_CHARACTERS,
    GENERIC_SUFFIXES,
    SOVEREIGNTY_TERMS,
    NATIONAL_SYMBOLS,
    BANNED_WORDS,
    FOREIGN_PLACES,
    NATIONAL_LEADERS,
    TV_CHANNEL_NAMES,
    NON_PERIODICAL_WORDS,
    SENSITIVE_PHRASES,
    PERIODICITY_KEYWORDS,
)


class RuleTrigger:
    """Represents a single rule violation."""
    def __init__(self, rule_id: str, rule_name: str, severity: str,
                 prgi_rule_number: int, message: str, matched: str = ""):
        self.rule_id = rule_id
        self.rule_name = rule_name
        self.severity = severity
        self.prgi_rule_number = prgi_rule_number
        self.message = message
        self.matched = matched

    def to_dict(self) -> dict:
        return {
            "rule": self.rule_name,
            "rule_id": self.rule_id,
            "severity": self.severity,
            "prgi_rule": self.prgi_rule_number,
            "message": self.message,
            "matched": self.matched,
        }


def run_all_rules(
    title: str,
    normalized_title: str,
    applicant_name: Optional[str] = None,
    state: Optional[str] = None,
    nlp_enrichment: Optional[dict] = None,
) -> Dict:
    """
    Run all 18 PRGI admissibility rule checks against a proposed title.
    
    Now augmented with NLP enrichment data:
      - NER-detected persons trigger Rule 6/14 warnings for unknown names.
      - NER-detected foreign GPEs trigger Rule 13 for unknown locations.
      - NER-detected organizations trigger Rule 12 for unknown agencies.
      - POS-detected periodicity adjectives strengthen Rule 8 signals.

    Returns a dict with triggered rules, counts, and max severity.
    """
    triggers: List[RuleTrigger] = []
    tokens = normalized_title.lower().split()
    title_lower = normalized_title.lower()
    original_lower = title.lower()

    # Unpack NLP enrichment data safely
    _entities = (nlp_enrichment or {}).get("entities", {})
    _pos = (nlp_enrichment or {}).get("pos", {})
    _ner_persons = _entities.get("persons", [])
    _ner_foreign_gpes = _entities.get("foreign_locations", [])
    _ner_orgs = _entities.get("organizations", [])
    _pos_periodicity_adj = _pos.get("periodicity_as_adjective", False)

    # ── Rule 1: Generic / Root Word Detection ──────────────────
    if len(tokens) == 1:
        if tokens[0] in GENERIC_ROOT_WORDS:
            triggers.append(RuleTrigger(
                "PRGI_R01", "Generic Root Word",
                "critical", 1,
                f"Single generic/root word title '{tokens[0]}' not registrable. "
                "Titles should preferably contain more than one distinct meaningful term.",
                tokens[0],
            ))
        else:
            # Even if not in list, single-word titles are discouraged
            triggers.append(RuleTrigger(
                "PRGI_R01_WARN", "Single Word Title",
                "high", 1,
                f"Single-word title '{tokens[0]}' may not be registrable. "
                "PRGI prefers multi-word titles with distinct meaningful terms.",
                tokens[0],
            ))

    # ── Rule 2: Phonetic/Visual Similarity (handled by similarity engine L3)
    # This rule is enforced by the similarity scoring pipeline, not here.

    # ── Rule 3: Negative Connotation / Offensive Content ───────
    for word in OFFENSIVE_WORDS:
        if word in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R03", "Offensive / Negative Connotation",
                "critical", 3,
                f"Title contains word '{word}' with negative/offensive connotation. "
                "PRGI prohibits titles offensive to public sentiments.",
                word,
            ))

    # ── Rule 4: Pure Abbreviation / Numeral Check ──────────────
    if re.match(r'^[A-Z0-9\s\.]+$', title.strip()) and len(tokens) <= 2:
        has_meaningful = any(len(t) > 3 and t.isalpha() for t in title.split())
        if not has_meaningful:
            triggers.append(RuleTrigger(
                "PRGI_R04", "Pure Abbreviation / Numeral",
                "high", 4,
                "Title appears to be pure abbreviation/numeral. "
                "Only considered if meaningfully attached with other words.",
                title.strip(),
            ))

    # Check for numeral-only tokens
    numeral_tokens = [t for t in title.split() if re.match(r'^\d+$', t)]
    if numeral_tokens and len(numeral_tokens) == len(title.split()):
        triggers.append(RuleTrigger(
            "PRGI_R04_NUM", "Pure Numeral Title",
            "critical", 4,
            "Title consists entirely of numerals. Not registrable.",
            title.strip(),
        ))

    # ── Rule 5: Combination of Existing Titles (Enhanced) ─────────────
    # Explicit multi-title combination detection (Req 3c):
    # Check if the submitted title contains meaningful tokens from TWO OR MORE
    # distinct registered titles at once — e.g., 'Hindu Indian Express'
    # is a combination of 'Hindu' + 'Indian Express'.
    #
    # We use a simplified heuristic here (against known big titles).
    # Deep combination detection is also partially caught by high structural
    # similarity in the L3 engine.
    _KNOWN_MAJOR_TITLES = [
        ("hindu", "hindustan"), ("times", "india times"), ("express", "indian express"),
        ("tribune", "tribune"), ("telegraph", "the telegraph"), ("dawn", "tribune dawn"),
        ("pioneer", "the pioneer"), ("mint", "live mint"), ("wire", "the wire"),
        ("scroll", "scroll india"), ("quint", "the quint"),
    ]
    non_distinctive = {"the", "a", "an", "of", "and", "in", "for", "with",
                       "ka", "ki", "ke", "aur", "ek", "ye", "wo", "se"}
    meaningful_tokens = [t for t in tokens if t not in non_distinctive and len(t) > 2]

    # Check if title is just a union of non-distinctive terms
    if len(meaningful_tokens) < len(tokens) and len(meaningful_tokens) <= 1:
        triggers.append(RuleTrigger(
            "PRGI_R05_WARN", "Mostly Non-Distinctive Terms",
            "moderate", 5,
            "Title mostly consists of non-distinctive terms (articles, prepositions). "
            "May not create a significantly different title.",
            " ".join(tokens),
        ))

    # Cross-check meaningful tokens against multiple known major title families
    if len(meaningful_tokens) >= 2:
        matched_families = set()
        for token in meaningful_tokens:
            for i, family in enumerate(_KNOWN_MAJOR_TITLES):
                if token in family:
                    matched_families.add(i)
        if len(matched_families) >= 2:
            triggers.append(RuleTrigger(
                "PRGI_R05_COMBO", "Combination of Existing Titles",
                "high", 5,
                f"Title appears to combine words from multiple registered major publications "
                f"({', '.join(meaningful_tokens)}). "
                "Creating titles by combining existing ones is not permitted under PRGI Guideline 5.",
                " + ".join(meaningful_tokens),
            ))

    # ── Rule 6: Owner / Publisher Name Check ───────────────────
    if applicant_name:
        applicant_parts = applicant_name.lower().split()
        for name_part in applicant_parts:
            if name_part in title_lower and len(name_part) > 2:
                triggers.append(RuleTrigger(
                    "PRGI_R06", "Owner/Publisher Name in Title",
                    "high", 6,
                    f"Title contains applicant name '{name_part}'. "
                    "Titles denoting name of owner/publisher are not allowed.",
                    name_part,
                ))
                break

    # Also check common Indian first names as suffix/prefix pattern
    for name in COMMON_FIRST_NAMES:
        pattern = rf'\b{re.escape(name)}\b'
        if re.search(pattern, title_lower):
            # Only warn — name might be part of a proper noun
            triggers.append(RuleTrigger(
                "PRGI_R06_WARN", "Common Name Pattern",
                "moderate", 6,
                f"Title contains common personal name '{name}'. "
                "Verify it is not the owner/publisher's name.",
                name,
            ))
            break  # One warning is enough

    # ── Rule 7: Non-Text Characters ────────────────────────────
    found_chars = set(title) & PROHIBITED_CHARACTERS
    if found_chars:
        triggers.append(RuleTrigger(
            "PRGI_R07", "Prohibited Characters",
            "critical", 7,
            f"Title contains prohibited characters: {found_chars}. "
            "Signs, symbols, mathematical symbols, emojis, logos, etc. not allowed.",
            "".join(found_chars),
        ))

    # Check for emojis
    emoji_pattern = re.compile(
        "[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF\U00002702-\U000027B0]+",
        flags=re.UNICODE,
    )
    if emoji_pattern.search(title):
        triggers.append(RuleTrigger(
            "PRGI_R07_EMOJI", "Emoji in Title",
            "critical", 7,
            "Title contains emojis, which are prohibited in periodical titles.",
            "",
        ))

    # ── Rule 8: Generic Prefix/Suffix Check ────────────────────
    if len(tokens) >= 2:
        # Check if title is just an existing title + generic suffix/prefix
        for suffix in GENERIC_SUFFIXES:
            if suffix in tokens:
                other_tokens = [t for t in tokens if t != suffix]
                if len(other_tokens) <= 1:
                    triggers.append(RuleTrigger(
                        "PRGI_R08", "Generic Prefix/Suffix Only",
                        "high", 8,
                        f"Title may be formed by adding generic term '{suffix}' to "
                        "an existing word. Adding city names, periodicity, language "
                        "or articles to existing titles is not approved.",
                        suffix,
                    ))
                    break

    # Check for redundant periodicity markers (e.g., "Saptahik Weekly")
    hindi_perio = {"dainik": "daily", "saptahik": "weekly", "pakshik": "fortnightly",
                   "masik": "monthly", "sandhya": "evening"}
    found_perio = [t for t in tokens if t in hindi_perio or t in
                   {"daily", "weekly", "monthly", "evening", "fortnightly"}]
    if len(found_perio) >= 2:
        triggers.append(RuleTrigger(
            "PRGI_R08_REDUNDANT", "Redundant Periodicity",
            "high", 8,
            f"Title contains redundant periodicity markers: {found_perio}. "
            "E.g. 'Saptahik Weekly' or 'Daily Dainik News' not allowed.",
            " ".join(found_perio),
        ))

    # ── Rule 9: Judicial Pronouncement (informational) ─────────
    # Cannot be auto-detected — flagged as manual review point
    # in the decision layer.

    # ── Rule 10: Sovereignty / Security Terms ──────────────────
    for term in SOVEREIGNTY_TERMS:
        if term in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R10", "Sovereignty / Security Concern",
                "critical", 10,
                f"Title contains sovereignty/security term '{term}'. "
                "May affect sovereignty and integrity of India.",
                term,
            ))

    # ── Rule 11: National Symbols / Misleading Association ─────
    for symbol in NATIONAL_SYMBOLS:
        if symbol in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R11", "National Symbol / Emblem",
                "critical", 11,
                f"Title contains national symbol reference '{symbol}'. "
                "Violates Emblems and Names Act, 1950.",
                symbol,
            ))

    # ── Rule 12: Government Orgs / Regulatory Agencies ─────────
    for term in BANNED_WORDS:
        if term in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R12", "Government / Regulatory Body Name",
                "critical", 12,
                f"Title contains government/regulatory term '{term}'. "
                "Titles suggesting misleading association with government "
                "bodies/agencies are not registrable.",
                term,
            ))

    # ── Rule 13: Foreign Places ────────────────────────────────
    for place in FOREIGN_PLACES:
        if place in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R13", "Foreign Place Name",
                "high", 13,
                f"Title references foreign location '{place}'. "
                "Foreign place names not corresponding to publication "
                "state/place are not allowed.",
                place,
            ))

    # ── Rule 14: National Leaders ──────────────────────────────
    for leader in NATIONAL_LEADERS:
        if leader in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R14", "National Leader Name",
                "high", 14,
                f"Title references national leader '{leader}'. "
                "Names of national leaders or resembling them are not "
                "registrable unless authorized.",
                leader,
            ))

    # ── Rule 15: TV Channel / Radio Names ──────────────────────
    for channel in TV_CHANNEL_NAMES:
        if channel in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R15", "TV/Radio Channel Name",
                "high", 15,
                f"Title matches registered TV/Radio channel '{channel}'. "
                "Channel names not available unless applied by owner.",
                channel,
            ))

    # ── Rule 16: Well-Known Publication Titles ─────────────────
    # Handled by similarity engine — high similarity to famous titles
    # gets flagged through L3 scoring.

    # ── Rule 17: Non-Periodical Type Words ─────────────────────
    for word in NON_PERIODICAL_WORDS:
        if word in title_lower:
            triggers.append(RuleTrigger(
                "PRGI_R17", "Non-Periodical Publication Type",
                "critical", 17,
                f"Title contains non-periodical term '{word}'. "
                "Publications like advertisements, classifieds, tenders, "
                "calendars, directories, etc. cannot be registered as periodicals.",
                word,
            ))

    # ── Rule 18: Transfer restriction — handled at workflow level.

    # ── Additional Engine Checks ───────────────────────────────

    # Sensitive phrases (composite check)
    for phrase in SENSITIVE_PHRASES:
        if phrase in title_lower:
            triggers.append(RuleTrigger(
                "SENSITIVE", "Sensitive Phrase",
                "high", 12,
                f"Title contains sensitive phrase '{phrase}'. "
                "Requires manual review.",
                phrase,
            ))

    # Periodicity keyword embedded in title
    if any(p in tokens for p in PERIODICITY_KEYWORDS):
        triggers.append(RuleTrigger(
            "PERIO_EMBED", "Periodicity in Title",
            "moderate", 8,
            "Title embeds a periodicity keyword. May reduce distinctiveness.",
            ", ".join(p for p in PERIODICITY_KEYWORDS if p in tokens),
        ))

    # Unicode homoglyph / mixed script detection
    scripts = set()
    for char in normalized_title:
        if char.isalpha():
            script = unicodedata.name(char, "").split()[0] if unicodedata.name(char, "") else "UNKNOWN"
            scripts.add(script)
    if len(scripts) > 2:  # Allow Latin + one other
        triggers.append(RuleTrigger(
            "MIXED_SCRIPT", "Mixed Script Detected",
            "moderate", 2,
            f"Title uses {len(scripts)} different scripts: {scripts}. "
            "May indicate homoglyph evasion attempt.",
            "",
        ))

    # ── Regulatory Lexicon Scoring ─────────────────────────────
    regulatory_terms = {
        "act", "section", "provision", "clause", "notification",
        "circular", "directive", "ordinance", "statute", "regulation",
        "decree", "order", "proclamation", "gazette",
    }
    reg_count = sum(1 for t in tokens if t in regulatory_terms)
    if reg_count >= 2:
        triggers.append(RuleTrigger(
            "REG_LEXICON", "Regulatory Language Density",
            "high", 12,
            f"Title contains {reg_count} regulatory/legal terms. "
            "May suggest misleading official association.",
            "",
        ))

    # ── NLP-Enhanced Rule Checks (Dynamic NER + POS) ────────────

    # NER: Unknown person names not caught by static COMMON_FIRST_NAMES/NATIONAL_LEADERS
    if _ner_persons:
        for person in _ner_persons:
            # Only flag if not already caught by the static list checks above
            person_lower = person.lower()
            already_flagged = any(
                leader in person_lower for leader in NATIONAL_LEADERS
            ) or any(
                name in person_lower for name in COMMON_FIRST_NAMES
            )
            if not already_flagged:
                triggers.append(RuleTrigger(
                    "NER_PERSON", "NER-Detected Person Name",
                    "moderate", 14,
                    f"NLP model detected a person name '{person}' in the title. "
                    "Verify it is not the owner's name or a national leader.",
                    person,
                ))

    # NER: Foreign GPEs not in the static FOREIGN_PLACES list
    if _ner_foreign_gpes:
        for gpe in _ner_foreign_gpes:
            gpe_lower = gpe.lower()
            already_flagged = any(place in gpe_lower for place in FOREIGN_PLACES)
            if not already_flagged:
                triggers.append(RuleTrigger(
                    "NER_FOREIGN_GPE", "NER-Detected Foreign Location",
                    "high", 13,
                    f"NLP model detected a geographical entity '{gpe}' that may be a "
                    "foreign place or not correspond to the publication's state.",
                    gpe,
                ))

    # NER: Unknown organizations that may suggest misleading regulatory association
    if _ner_orgs:
        for org in _ner_orgs:
            org_lower = org.lower()
            already_flagged = any(term in org_lower for term in BANNED_WORDS)
            if not already_flagged and len(org) > 3:
                triggers.append(RuleTrigger(
                    "NER_ORG", "NER-Detected Organization Name",
                    "moderate", 12,
                    f"NLP model detected an organization name '{org}' in the title. "
                    "Titles suggesting regulatory/government association need review.",
                    org,
                ))

    # POS: Periodicity used as adjective — strengthens Rule 8 signal
    if _pos_periodicity_adj and not any(r.rule_id == "PERIO_EMBED" for r in triggers
                                         if hasattr(r, 'rule_id')):
        triggers.append(RuleTrigger(
            "POS_PERIO_ADJ", "Periodicity Adjective Detected",
            "moderate", 8,
            "POS tagger identified a periodicity word (Daily/Weekly/etc.) used as an "
            "adjective modifying the title. This may reduce the title's distinctiveness "
            "per PRGI Guideline 8.",
            "",
        ))

    # ── Build Summary ──────────────────────────────────────────
    severity_order = {"critical": 4, "high": 3, "moderate": 2, "low": 1}
    max_severity = "low"
    for t in triggers:
        if severity_order.get(t.severity, 0) > severity_order.get(max_severity, 0):
            max_severity = t.severity

    return {
        "total_rules": 18,
        "triggered_count": len(triggers),
        "max_severity": max_severity,
        "triggered": [t.to_dict() for t in triggers],
        "is_auto_reject": max_severity == "critical",
        "prgi_rules_checked": list(range(1, 19)),
    }
