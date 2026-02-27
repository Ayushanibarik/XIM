"""
PRAMANIKA — Custom Indic Phonetic Algorithm
Replaces generic English algorithms (Soundex/Metaphone) with a robust, bespoke Romanized Indian Name ruleset.
"""
import re

def normalize_indic_vowels(text: str) -> str:
    """Standardizes non-critical vowels for Indian names."""
    text = re.sub(r'ee', 'i', text)
    text = re.sub(r'oo', 'u', text)
    text = re.sub(r'ou', 'au', text)
    # Strip terminal 'a' that are often silent or interchangeable (e.g. Ram vs Rama)
    if len(text) > 3 and text.endswith('a'):
        text = text[:-1]
    return text

def normalize_indic_consonants(text: str) -> str:
    """
    Standardize aspirates, palatals, and common Indian spelling variations.
    """
    # Palatals and sibilants
    text = re.sub(r'sh', 's', text)
    text = re.sub(r'cch', 'ch', text)
    text = re.sub(r'chh', 'ch', text)
    
    # Aspirates (bh -> b, dh -> d, kh -> k, gh -> g, ph -> p, th -> t)
    text = re.sub(r'bh', 'b', text)
    text = re.sub(r'dh', 'd', text)
    text = re.sub(r'kh', 'k', text)
    text = re.sub(r'gh', 'g', text)
    text = re.sub(r'ph', 'f', text) # 'ph' often sounds like 'f' (Phool vs Fool)
    text = re.sub(r'th', 't', text)
    text = re.sub(r'jh', 'j', text)
    
    # W/V interchangeability (Vani vs Wani)
    text = re.sub(r'w', 'v', text)
    
    # K/Q/C interchangeability
    text = re.sub(r'q', 'k', text)
    text = re.sub(r'c(?!h)', 'k', text) # C not followed by H is K (e.g. 'Calcutta' -> 'Kalkutta')
    
    # Z/J interchangeability
    text = re.sub(r'z', 'j', text)
    
    # Y/I interchangeability at the end or middle
    text = re.sub(r'y', 'i', text)
    
    # Remove geminates (double consonants: 'tt' -> 't', 'nn' -> 'n')
    text = re.sub(r'([a-z])\1+', r'\1', text)
    
    return text

def strip_vowels_except_first(text: str) -> str:
    """
    Indian phonetics rely heavily on consonant skeletons. 
    Removing internal vowels creates a pure phonetic skeleton.
    """
    if not text: return ""
    first_char = text[0]
    rest = re.sub(r'[aeiou]', '', text[1:])
    return first_char + rest

def generate_indic_phonetic_code(word: str) -> str:
    """
    Generate a phonetic skeletal code for an Indian Romanized word.
    Example: 
      'Bhoomi' -> 'bomi' -> 'bomi' -> 'bm'
      'Bhumi'  -> 'bumi' -> 'bumi' -> 'bm'
      'Kranthi'-> 'kranti' -> 'krant' -> 'krnt'
      'Kranti' -> 'kranti' -> 'krant' -> 'krnt'
    """
    word = word.lower().strip()
    if not word: return ""
    
    word = normalize_indic_vowels(word)
    word = normalize_indic_consonants(word)
    code = strip_vowels_except_first(word)
    
    # Pad to minimum length if needed, or cut (standard phonetic algorithm behavior)
    return code[:6] # 6 character skeletal limit

def custom_indic_phonetic_similarity(a: str, b: str) -> float:
    """
    Calculate similarity based on our Custom Indic Phonetic Algorithm.
    Returns a score from 0.0 to 1.0.
    """
    if not a or not b: return 0.0
    
    tokens_a = a.split()
    tokens_b = b.split()
    
    if not tokens_a or not tokens_b: return 0.0
    
    matches = 0
    total = max(len(tokens_a), len(tokens_b))
    
    for ta in tokens_a:
        code_a = generate_indic_phonetic_code(ta)
        for tb in tokens_b:
            code_b = generate_indic_phonetic_code(tb)
            # If the skeletal phonetic codes match, or are extremely similar
            if code_a == code_b and code_a != "":
                matches += 1
                break
            elif len(code_a) > 2 and len(code_b) > 2:
                # If they share 75%+ skeletal structure
                import math
                from rapidfuzz.distance import Levenshtein
                dist = Levenshtein.distance(code_a, code_b)
                if dist <= 1: # Only 1 consonant difference
                    matches += 0.8 # Partial match
                    break
                    
    return matches / max(total, 1)
