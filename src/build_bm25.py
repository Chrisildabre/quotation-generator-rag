import pandas as pd
import pickle
from pathlib import Path
from rank_bm25 import BM25Okapi

METADATA_PATH = Path("data/catalog_metadata.csv")
BM25_PATH = Path("data/bm25_index.pkl")

def simple_tokenize(text: str) -> list[str]:
    return text.lower().split()

def main():
    df = pd.read_csv(METADATA_PATH)
    tokenized_corpus = [simple_tokenize(str(t)) for t in df["text"]]

    bm25 = BM25Okapi(tokenized_corpus)

    with open(BM25_PATH, "wb") as f:
        pickle.dump(bm25, f)

    print(f"Built BM25 index over {len(tokenized_corpus)} items -> {BM25_PATH}")

if __name__ == "__main__":
    main()