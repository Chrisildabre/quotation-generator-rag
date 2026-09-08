import pandas as pd

golden = pd.read_csv("data/golden_set.csv")
catalog = pd.read_csv("data/processed_catalog.csv")

valid_ids = set(catalog["Item No"])
has_answer = golden["correct_item_no"].notna()

bad_rows = golden[has_answer & ~golden["correct_item_no"].isin(valid_ids)]
print(f"{len(bad_rows)} row(s) reference an Item No not found in the full catalog:")
print(bad_rows[["query", "correct_item_no"]])

print(f"\nTotal rows: {len(golden)}")
print(f"Rows with an answer: {has_answer.sum()}")
print(f"Rows expecting no-match: {(~has_answer).sum()}")

