import pandas as pd
import faiss
from pathlib import Path
from sentence_transformers import SentenceTransformer

INDEX_PATH = Path("data/catalog.faiss")
METADATA_PATH = Path("data/catalog_metadata.csv")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def search(query: str, top_k: int = 5):
    index = faiss.read_index(str(INDEX_PATH))
    metadata = pd.read_csv(METADATA_PATH)
    model = SentenceTransformer(MODEL_NAME)

    query_vec = model.encode([query], convert_to_numpy=True)
    faiss.normalize_L2(query_vec)

    scores, indices = index.search(query_vec, top_k)

    print(f"\nQuery: '{query}'")
    for score, idx in zip(scores[0], indices[0]):
        row = metadata.iloc[idx]
        print(f"  score={score:.3f} | {row['Item No']} | {row['text']}")

if __name__ == "__main__":
    for q in ["fevistik glue", "black polaris hoodie", "office chair"]:
        search(q)