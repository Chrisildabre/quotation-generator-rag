# import pandas as pd
# from pathlib import Path

# RAW_PATH = Path("data/Item_Master_Index.xlsx")
# OUT_PATH = Path("data/processed_catalog.csv")

# # Only the columns we actually need for retrieval + pricing
# COLUMNS_TO_KEEP = [
#     "Item No",
#     "Category",
#     "Sub Category",
#     "Class",
#     "Brand",
#     "Item Description",
#     "Search Description",
#     "Unit Cost",
#     "B2B Selling Price",
# ]

# def build_text_field(row: pd.Series) -> str:
#     """
#     The field that gets embedded for retrieval.
#     Keeping this in one place (instead of scattered across notebooks)
#     so we can A/B test different combinations later.
#     """
#     parts = [
#         str(row.get("Category", "")),
#         str(row.get("Sub Category", "")),
#         str(row.get("Brand", "")),
#         str(row.get("Item Description", "")),
#     ]
#     return " ".join(p for p in parts if p and p.lower() != "nan")

# def main():
#     df = pd.read_excel(RAW_PATH, sheet_name="Dump")
#     df = df[COLUMNS_TO_KEEP].copy()

#     # Drop rows with no description — nothing to embed or quote
#     df = df.dropna(subset=["Item Description"])

#     df["text"] = df.apply(build_text_field, axis=1)

#     df.to_csv(OUT_PATH, index=False)
#     print(f"Processed {len(df)} items -> {OUT_PATH}")
#     print(df[["Item No", "text"]].head(5))

# if __name__ == "__main__":
#     main()



import pandas as pd
from pathlib import Path

RAW_PATH = Path("data/Item_Master_Index.xlsx")
OUT_PATH = Path("data/processed_catalog.csv")

COLUMNS_TO_KEEP = [
    "Item No",
    "Category",
    "Sub Category",
    "Class",
    "Brand",
    "Item Description",
    "Search Description",
    "Unit Cost",
    "B2B Selling Price",
]

def build_description_text(row: pd.Series) -> str:
    """
    Only the item's own brand + description drive matching now.
    Category/Sub Category were diluting near-duplicate distinctions
    (color, size, weight) with shared boilerplate text repeated across
    hundreds of unrelated products. They remain in the CSV as separate
    columns for filtering later, just not embedded/tokenized for matching.
    """
    parts = [
        str(row.get("Brand", "")),
        str(row.get("Item Description", "")),
    ]
    return " ".join(p for p in parts if p and p.lower() != "nan")

def main():
    df = pd.read_excel(RAW_PATH, sheet_name="Dump")
    df = df[COLUMNS_TO_KEEP].copy()

    df = df.dropna(subset=["Item Description"])

    # Fix known typo in source catalog data before it gets embedded/tokenized
    df["Item Description"] = df["Item Description"].str.replace(
        "Caapacity", "Capacity", case=False, regex=False
    )

    df["text"] = df.apply(build_description_text, axis=1)

    df.to_csv(OUT_PATH, index=False)
    print(f"Processed {len(df)} items -> {OUT_PATH}")
    print(df[["Item No", "text"]].head(5))

if __name__ == "__main__":
    main()