# import os
# os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
# os.environ["TOKENIZERS_PARALLELISM"] = "false"
# os.environ["OMP_NUM_THREADS"] = "1"

# from sentence_transformers import CrossEncoder
# from src.hybrid_search import HybridSearcher
# import torch

# torch.set_num_threads(1)
# CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# HOUSE_BRAND = "WORKSTORE"
# HOUSE_BRAND_BOOST = 0.0  # additive boost to cross-encoder score; tune later via eval harness

# # class Reranker:
# #     def __init__(self):
# #         self.model = CrossEncoder(CROSS_ENCODER_MODEL)

# #     def rerank(
# #         self,
# #         query: str,
# #         candidates: list[dict],
# #         top_k: int = 5,
# #         brand_mentioned: bool = True,
# #     ):
# #         pairs = [(query, c["text"]) for c in candidates]
# #         scores = self.model.predict(pairs)

# #         for c, s in zip(candidates, scores):
# #             c["cross_encoder_score"] = float(s)

# #             # Business rule: if the customer didn't name a brand,
# #             # nudge house-brand items up rather than letting pure
# #             # semantic similarity decide.
# #             is_house_brand = str(c.get("brand", "")).strip().upper() == HOUSE_BRAND
# #             if not brand_mentioned and is_house_brand:
# #                 c["cross_encoder_score"] += HOUSE_BRAND_BOOST
# #                 c["house_brand_boost_applied"] = True
# #             else:
# #                 c["house_brand_boost_applied"] = False

# #             c["cross_encoder_score"] = round(c["cross_encoder_score"], 4)

# #         reranked = sorted(candidates, key=lambda x: x["cross_encoder_score"], reverse=True)
# #         return reranked[:top_k]


# if __name__ == "__main__":
#     searcher = HybridSearcher()
#     reranker = Reranker()

#     # "office chair" has no brand named -> house brand should get boosted
#     # "vj interior office chair" DOES name a brand -> no boost should apply
#     test_cases = [
#         ("office chair", False),
#         ("vj interior office chair", True),
#     ]

#     for query, brand_mentioned in test_cases:
#         print(f"\nQuery: '{query}' (brand_mentioned={brand_mentioned})")
#         candidates = searcher.search(query, top_k=15)
#         print("  [all candidates before reranking:]")
#         for c in candidates:
#             print(f"    {c['item_no']} | {c['brand']} | {c['text']}")
#         print(f"---------------------------------------------------------------")
#         top = reranker.rerank(query, candidates, top_k=5, brand_mentioned=brand_mentioned)
#         for r in top:
#             flag = " <- boosted" if r["house_brand_boost_applied"] else ""
#             print(f"  ce={r['cross_encoder_score']} | {r['item_no']} | {r['brand']} | {r['text']}{flag}")






import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import ast
from sentence_transformers import CrossEncoder
from src.hybrid_search import HybridSearcher
from src.attribute_extract import extract_attribute

CROSS_ENCODER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
HOUSE_BRAND = "WORKSTORE"
HOUSE_BRAND_BOOST = 3.0  # confirmed via ablation test — validated as helpful, not the main accuracy driver

ATTRIBUTE_MATCH_BOOST = 1.5      # placeholder — needs validation via eval sweep
ATTRIBUTE_MISMATCH_PENALTY = -1.5  # placeholder — needs validation via eval sweep


def _parse_attribute(raw):
    """
    Catalog attributes round-trip through CSV as strings like "(15.0, 'g')"
    or the literal string "None". This safely converts them back to a real
    tuple (or None) without using eval() on data we don't fully control.
    """
    if raw is None:
        return None
    if isinstance(raw, tuple):
        return raw
    if isinstance(raw, str):
        if raw == "None" or raw.strip() == "":
            return None
        try:
            return ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            return None
    return None


class Reranker:
    def __init__(self):
        self.model = CrossEncoder(CROSS_ENCODER_MODEL)

    def rerank(
        self,
        query: str,
        candidates: list[dict],
        top_k: int = 5,
        brand_mentioned: bool = True,
    ):
        pairs = [(query, c["text"]) for c in candidates]
        scores = self.model.predict(pairs)

        query_attr = extract_attribute(query)

        for c, s in zip(candidates, scores):
            c["cross_encoder_score"] = float(s)

            # Business rule: if the customer didn't name a brand,
            # nudge house-brand items up rather than letting pure
            # semantic similarity decide.
            is_house_brand = str(c.get("brand", "")).strip().upper() == HOUSE_BRAND
            if not brand_mentioned and is_house_brand:
                c["cross_encoder_score"] += HOUSE_BRAND_BOOST
                c["house_brand_boost_applied"] = True
            else:
                c["house_brand_boost_applied"] = False

            # Numeric attribute matching (weight, size, volume, etc.) —
            # disambiguates near-identical SKUs that differ only by a number+unit.
            candidate_attr = _parse_attribute(c.get("attribute"))
            c["attribute_match"] = None

            if query_attr and candidate_attr:
                if query_attr == candidate_attr:
                    c["cross_encoder_score"] += ATTRIBUTE_MATCH_BOOST
                    c["attribute_match"] = True
                else:
                    c["cross_encoder_score"] += ATTRIBUTE_MISMATCH_PENALTY
                    c["attribute_match"] = False

            c["cross_encoder_score"] = round(c["cross_encoder_score"], 4)

        reranked = sorted(candidates, key=lambda x: x["cross_encoder_score"], reverse=True)
        return reranked[:top_k]


if __name__ == "__main__":
    searcher = HybridSearcher()
    reranker = Reranker()

    test_cases = [
        ("office chair", False),
        ("vj interior office chair", True),
        ("15 gram glue stick", False),
    ]

    for query, brand_mentioned in test_cases:
        print(f"\nQuery: '{query}' (brand_mentioned={brand_mentioned})")
        candidates = searcher.search(query, top_k=15)
        top = reranker.rerank(query, candidates, top_k=5, brand_mentioned=brand_mentioned)
        for r in top:
            flags = []
            if r["house_brand_boost_applied"]:
                flags.append("house-brand boosted")
            if r["attribute_match"] is True:
                flags.append("attribute matched")
            elif r["attribute_match"] is False:
                flags.append("attribute MISMATCH")
            flag_str = f" <- {', '.join(flags)}" if flags else ""
            print(f"  ce={r['cross_encoder_score']} | {r['item_no']} | {r['brand']} | {r['text']}{flag_str}")