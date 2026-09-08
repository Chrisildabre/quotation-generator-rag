import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import pandas as pd
from pathlib import Path

from src.hybrid_search import HybridSearcher
from src.rerank import Reranker

GOLDEN_SET_PATH = Path("data/golden_set.csv")

def evaluate_retrieval(k_values=(1, 3, 5)):
    """
    Measures whether the CORRECT item appears in the top-k results
    from hybrid search, BEFORE reranking. Tells us how good raw
    retrieval is, independent of reranking or business-rule boosts.
    """
    golden = pd.read_csv(GOLDEN_SET_PATH)
    searcher = HybridSearcher()

    results = {k: 0 for k in k_values}
    total_with_answer = 0

    for _, row in golden.iterrows():
        if pd.isna(row["correct_item_no"]):
            continue  # these rows test threshold behavior, not retrieval recall
        total_with_answer += 1

        candidates = searcher.search(row["query"], top_k=max(k_values))
        retrieved_ids = [c["item_no"] for c in candidates]

        for k in k_values:
            if row["correct_item_no"] in retrieved_ids[:k]:
                results[k] += 1

    print("=== Retrieval-only (hybrid search, pre-rerank) ===")
    for k in k_values:
        recall = results[k] / total_with_answer if total_with_answer else 0
        print(f"  Recall@{k}: {recall:.2%} ({results[k]}/{total_with_answer})")


# def evaluate_end_to_end(confidence_threshold: float):
#     """
#     Measures full pipeline accuracy: extraction is skipped here
#     (we're testing retrieval+rerank+threshold, not the LLM),
#     so 'query' in the golden set stands in for post-extraction text.
#     """
#     golden = pd.read_csv(GOLDEN_SET_PATH)
#     searcher = HybridSearcher()
#     reranker = Reranker()

#     correct = 0
#     correctly_flagged_no_match = 0
#     wrong_confident_match = 0
#     total = len(golden)

#     for _, row in golden.iterrows():
#         brand_mentioned = bool(row["brand_mentioned"])
#         candidates = searcher.search(row["query"], top_k=15)
#         top = reranker.rerank(row["query"], candidates, top_k=1, brand_mentioned=brand_mentioned)
#         best = top[0]

#         has_correct_answer = pd.notna(row["correct_item_no"])
#         is_confident = best["cross_encoder_score"] >= confidence_threshold

#         if not has_correct_answer:
#             # This case SHOULD have no confident match
#             if not is_confident:
#                 correctly_flagged_no_match += 1
#             else:
#                 wrong_confident_match += 1
#         else:
#             if is_confident and best["item_no"] == row["correct_item_no"]:
#                 correct += 1
#             elif is_confident:
#                 wrong_confident_match += 1  # confidently wrong -- the worst failure mode

    # print(f"\n=== End-to-end (confidence_threshold={confidence_threshold}) ===")
    # print(f"  Correct confident matches: {correct}/{total}")
    # print(f"  Correctly flagged as no-match: {correctly_flagged_no_match}")
    # print(f"  WRONG but confident (bad!): {wrong_confident_match}")



def evaluate_end_to_end(confidence_threshold: float, verbose: bool = False):
    golden = pd.read_csv(GOLDEN_SET_PATH)
    searcher = HybridSearcher()
    reranker = Reranker()

    stats = {
        True: {"correct": 0, "wrong_confident": 0, "no_match_flagged": 0, "total": 0},
        False: {"correct": 0, "wrong_confident": 0, "no_match_flagged": 0, "total": 0},
    }
    wrong_examples = []

    for _, row in golden.iterrows():
        brand_mentioned = bool(row["brand_mentioned"])
        candidates = searcher.search(row["query"], top_k=15)
        top = reranker.rerank(row["query"], candidates, top_k=1, brand_mentioned=brand_mentioned)
        best = top[0]

        has_correct_answer = pd.notna(row["correct_item_no"])
        is_confident = best["cross_encoder_score"] >= confidence_threshold
        stats[brand_mentioned]["total"] += 1

        if not has_correct_answer:
            if not is_confident:
                stats[brand_mentioned]["no_match_flagged"] += 1
            else:
                stats[brand_mentioned]["wrong_confident"] += 1
                wrong_examples.append((row["query"], "N/A (should be no-match)", best["item_no"], best["cross_encoder_score"], best.get("house_brand_boost_applied", False)))
        else:
            if is_confident and best["item_no"] == row["correct_item_no"]:
                stats[brand_mentioned]["correct"] += 1
            elif is_confident:
                stats[brand_mentioned]["wrong_confident"] += 1
                wrong_examples.append((row["query"], row["correct_item_no"], best["item_no"], best["cross_encoder_score"], best.get("house_brand_boost_applied", False)))

    print(f"\n=== End-to-end (confidence_threshold={confidence_threshold}) ===")
    for bm, label in [(True, "brand_mentioned=True"), (False, "brand_mentioned=False")]:
        s = stats[bm]
        print(f"  [{label}] correct={s['correct']}/{s['total']}  wrong_confident={s['wrong_confident']}  flagged_no_match={s['no_match_flagged']}")

    if verbose:
        print("\n  Wrong-confident examples (query | expected | got | score | boosted?):")
        for q, exp, got, score, boosted in wrong_examples:
            print(f"    '{q}' | expected={exp} | got={got} | score={score} | boosted={boosted}")

if __name__ == "__main__":
    evaluate_retrieval()
    for threshold in [3.0, 4.0, 5.0, 6.0]:
        evaluate_end_to_end(confidence_threshold=threshold)