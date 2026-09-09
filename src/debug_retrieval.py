# src/debug_retrieval.py
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import pandas as pd
from pathlib import Path
from src.hybrid_search import HybridSearcher

golden = pd.read_csv("data/golden_set.csv")
searcher = HybridSearcher()

for _, row in golden.iterrows():
    if pd.isna(row["correct_item_no"]):
        continue
    # src/debug_retrieval.py — change top_k from 5 to 15 for this check

    

    candidates = searcher.search(row["query"], top_k=25)
    retrieved_ids = [c["item_no"] for c in candidates]
    hit = row["correct_item_no"] in retrieved_ids
    if not hit:
        # print(f"\nMISS: '{row['query']}' (brand_mentioned={row['brand_mentioned']})")
        # print(f"  expected: {row['correct_item_no']}")
        # print(f"  got top5: {retrieved_ids}")
        print(f"\nSTILL MISSING even in top-15: '{row['query']}'")
    else:
        print("all hit")
        