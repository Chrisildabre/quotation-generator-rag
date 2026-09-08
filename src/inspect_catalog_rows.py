# src/inspect_catalog_rows.py
import pandas as pd

catalog = pd.read_csv("data/processed_catalog.csv")

item_nos_to_check = [
    100208010003,  # correct answer for "20 sheet" / "Kangaro 22-sheet" punch queries
    100208010001,  # correct answer for "11 sheet capacity" punch queries
    100211020014,  # correct answer for "medium violet stamp pad"
]

for item_no in item_nos_to_check:
    row = catalog[catalog["Item No"] == item_no]
    if row.empty:
        print(f"{item_no}: NOT FOUND in processed catalog")
        continue
    row = row.iloc[0]
    print(f"\nItem No: {item_no}")
    print(f"  Item Description: {row.get('Item Description')}")
    print(f"  Search Description: {row.get('Search Description')}")
    print(f"  text (what we embed): {row.get('text')}")