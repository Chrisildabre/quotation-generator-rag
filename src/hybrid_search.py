# import os
# os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
# os.environ["TOKENIZERS_PARALLELISM"] = "false"
# os.environ["OMP_NUM_THREADS"] = "1"

# import pandas as pd
# import pickle
# import faiss
# from pathlib import Path
# from sentence_transformers import SentenceTransformer

# from src.tokenizer import simple_tokenize

# faiss.omp_set_num_threads(1)

# INDEX_PATH = Path("data/catalog.faiss")
# METADATA_PATH = Path("data/catalog_metadata.csv")
# BM25_PATH = Path("data/bm25_index.pkl")
# MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# RRF_K = 60  # standard constant used in RRF literature; dampens the impact of any single rank

# class HybridSearcher:
#     def __init__(self):
#         self.index = faiss.read_index(str(INDEX_PATH))
#         self.metadata = pd.read_csv(METADATA_PATH)
#         with open(BM25_PATH, "rb") as f:
#             self.bm25 = pickle.load(f)
#         self.model = SentenceTransformer(MODEL_NAME)

#     def _dense_ranks(self, query: str, top_k: int) -> dict[int, int]:
#         query_vec = self.model.encode([query], convert_to_numpy=True)
#         faiss.normalize_L2(query_vec)
#         _, indices = self.index.search(query_vec, top_k)
#         return {idx: rank for rank, idx in enumerate(indices[0])}

#     def _sparse_ranks(self, query: str, top_k: int) -> dict[int, int]:
#         tokenized_query = simple_tokenize(query)
#         scores = self.bm25.get_scores(tokenized_query)
#         top_indices = scores.argsort()[::-1][:top_k]
#         return {idx: rank for rank, idx in enumerate(top_indices)}

#     def search(self, query: str, top_k: int = 10, candidate_pool: int = 75):
#         dense_ranks = self._dense_ranks(query, candidate_pool)
#         sparse_ranks = self._sparse_ranks(query, candidate_pool)

#         all_indices = set(dense_ranks) | set(sparse_ranks)

#         fused_scores = {}
#         for idx in all_indices:
#             score = 0.0
#             if idx in dense_ranks:
#                 score += 1 / (RRF_K + dense_ranks[idx])
#             if idx in sparse_ranks:
#                 score += 1 / (RRF_K + sparse_ranks[idx])
#             fused_scores[idx] = score

#         ranked = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

#         results = []
#         for idx, score in ranked:
#             row = self.metadata.iloc[idx]
#             results.append({
#                 "item_no": row["Item No"],
#                 "text": row["text"],
#                 "brand": row["Brand"],
#                 "rrf_score": round(score, 4),
#             })
#         return results


# if __name__ == "__main__":
#     searcher = HybridSearcher()
#     for q in ["fevistik glue", "black polaris hoodie", "office chair"]:
#         print(f"\nQuery: '{q}'")
#         for r in searcher.search(q, top_k=5):
#             print(f"  rrf={r['rrf_score']} | {r['item_no']} | {r['text']}")




import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import pandas as pd
import pickle
import faiss
from pathlib import Path
from sentence_transformers import SentenceTransformer

from src.tokenizer import simple_tokenize

faiss.omp_set_num_threads(1)

INDEX_PATH = Path("data/catalog.faiss")
METADATA_PATH = Path("data/catalog_metadata.csv")
BM25_PATH = Path("data/bm25_index.pkl")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

RRF_K = 60  # standard constant used in RRF literature; dampens the impact of any single rank

class HybridSearcher:
    def __init__(self):
        self.index = faiss.read_index(str(INDEX_PATH))
        self.metadata = pd.read_csv(METADATA_PATH)
        with open(BM25_PATH, "rb") as f:
            self.bm25 = pickle.load(f)
        self.model = SentenceTransformer(MODEL_NAME)

    def _dense_ranks(self, query: str, top_k: int) -> dict[int, int]:
        query_vec = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(query_vec)
        _, indices = self.index.search(query_vec, top_k)
        return {idx: rank for rank, idx in enumerate(indices[0])}

    def _sparse_ranks(self, query: str, top_k: int) -> dict[int, int]:
        tokenized_query = simple_tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        top_indices = scores.argsort()[::-1][:top_k]
        return {idx: rank for rank, idx in enumerate(top_indices)}

    def search(self, query: str, top_k: int = 10, candidate_pool: int = 75):
        dense_ranks = self._dense_ranks(query, candidate_pool)
        sparse_ranks = self._sparse_ranks(query, candidate_pool)

        all_indices = set(dense_ranks) | set(sparse_ranks)

        fused_scores = {}
        for idx in all_indices:
            score = 0.0
            if idx in dense_ranks:
                score += 1 / (RRF_K + dense_ranks[idx])
            if idx in sparse_ranks:
                score += 1 / (RRF_K + sparse_ranks[idx])
            fused_scores[idx] = score

        ranked = sorted(fused_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

        results = []
        for idx, score in ranked:
            row = self.metadata.iloc[idx]
            results.append({
                "item_no": row["Item No"],
                "text": row["text"],
                "brand": row["Brand"],
                "attribute": row.get("attribute"),
                "rrf_score": round(score, 4),
            })
        return results


if __name__ == "__main__":
    searcher = HybridSearcher()
    for q in ["fevistik glue", "black polaris hoodie", "office chair"]:
        print(f"\nQuery: '{q}'")
        for r in searcher.search(q, top_k=5):
            print(f"  rrf={r['rrf_score']} | {r['item_no']} | {r['text']}")