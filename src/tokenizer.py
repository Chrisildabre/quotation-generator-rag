# import re

# def simple_tokenize(text: str) -> list[str]:
#     text = str(text).lower()
#     text = re.sub(r"[^\w\s]", " ", text)  # strip punctuation instead of leaving it glued to words
#     return text.split()

import re

def simple_tokenize(text: str) -> list[str]:
    """
    Shared tokenizer for BOTH building the BM25 index (catalog side) and
    querying it (search side) — they must match or BM25 silently degrades.
    Strips leading/trailing punctuation (commas, periods, parens) but keeps
    internal hyphens intact, then also adds split/joined variants of
    hyphenated tokens so "DP-500", "DP 500", and "DP500" all have a chance
    to match each other.
    """
    text = str(text).lower()
    tokens = []
    for word in text.split():
        cleaned = re.sub(r"^[^\w-]+|[^\w-]+$", "", word)
        if not cleaned:
            continue
        tokens.append(cleaned)
        if "-" in cleaned:
            parts = [p for p in cleaned.split("-") if p]
            tokens.extend(parts)
            tokens.append("".join(parts))
    return tokens