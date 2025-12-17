import re
from difflib import SequenceMatcher

def normalize_phone(phone_str):
    """
    Cleans phone numbers for comparison.
    Removes dashes, spaces, +91, 0 prefix.
    """
    if not phone_str: return ""
    # Remove non-digits
    digits = re.sub(r'\D', '', str(phone_str))
    # Remove common prefixes to compare the core number
    if digits.startswith("91") and len(digits) > 10:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) > 10:
        digits = digits[1:]
    return digits

def normalize_text(text):
    """Basic text cleaning for names/addresses"""
    if not text: return ""
    return " ".join(str(text).lower().split())

def calculate_similarity(val1, val2):
    """Returns a score 0-100"""
    if not val1 or not val2:
        return 0.0
    return SequenceMatcher(None, val1, val2).ratio() * 100

def compare_field(field_name, original_val, candidate_val):
    """
    Decides if two values match based on field type.
    Returns: (Status, Score, Message)
    """
    if not candidate_val:
        return "MISSING", 0, "Field not found in source"

    if field_name == "practice_phone":
        clean_orig = normalize_phone(original_val)
        clean_cand = normalize_phone(candidate_val)
        
        # Exact match of core digits
        if clean_orig == clean_cand:
            return "MATCH", 100, "Phone numbers align"
        # Partial match (e.g. landline vs mobile)
        elif clean_orig in clean_cand or clean_cand in clean_orig:
             return "PARTIAL", 75, "Phone number substring match"
        else:
            return "MISMATCH", 0, f"Original: {original_val} vs Found: {candidate_val}"

    else:
        # Default String Comparison (Address, Timings)
        s1 = normalize_text(original_val)
        s2 = normalize_text(candidate_val)
        
        score = calculate_similarity(s1, s2)
        
        if score > 85:
            return "MATCH", score, "Data matches closely"
        elif score > 50:
            return "PARTIAL", score, "Significant deviation detected"
        else:
            return "MISMATCH", score, f"Low similarity ({int(score)}%)"