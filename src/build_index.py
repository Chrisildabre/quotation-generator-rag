import pandas as pd
import numpy as np
import faiss
from pathlib import Path
from sentence_transformers import SentenceTransformer

CATALOG_PATH = Path("data/processed_catalog.csv")
INDEX_PATH = Path("data/catalog.faiss")
METADATA_PATH = Path("data/catalog_metadata.csv")

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def main():
    df = pd.read_csv(CATALOG_PATH)
    print(f"Loaded {len(df)} items")

    model = SentenceTransformer(MODEL_NAME)

    # Embed all texts in one batch call — much faster than looping row by row
    embeddings = model.encode(
        df["text"].tolist(),
        show_progress_bar=True,
        convert_to_numpy=True,
    )

    # FAISS's inner-product index expects normalized vectors to behave like cosine similarity
    faiss.normalize_L2(embeddings)

    dimension = embeddings.shape[1]  # 384 for MiniLM-L6
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    faiss.write_index(index, str(INDEX_PATH))
    print(f"Saved FAISS index ({index.ntotal} vectors, dim={dimension}) -> {INDEX_PATH}")

    # Save metadata separately, in the SAME row order as the index,
    # so FAISS result position i maps directly to metadata row i
    df.to_csv(METADATA_PATH, index=False)
    print(f"Saved metadata -> {METADATA_PATH}")

if __name__ == "__main__":
    main()