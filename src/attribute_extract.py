import re

# Matches a number followed by a unit — e.g. "15g", "22 gms", "12 inch", "1kg"
UNIT_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s?(g|gm|gms|grams?|kg|kgs?|ml|l|cm|mm|inch(?:es)?|in)\b",
    re.IGNORECASE,
)

UNIT_NORMALIZATION = {
    "g": "g", "gm": "g", "gms": "g", "gram": "g", "grams": "g",
    "kg": "kg", "kgs": "kg",
    "ml": "ml", "l": "l",
    "cm": "cm", "mm": "mm",
    "inch": "inch", "inches": "inch", "in": "inch",
}

def extract_attribute(text: str):
    """
    Returns (value, unit) for the FIRST numeric+unit match found, normalized,
    or None if no such attribute is present. Used identically on both catalog
    item text and customer query text so they're directly comparable.
    """
    match = UNIT_PATTERN.search(str(text).lower())
    if not match:
        return None
    value = float(match.group(1))
    unit = UNIT_NORMALIZATION.get(match.group(2).lower())
    return (value, unit) if unit else None