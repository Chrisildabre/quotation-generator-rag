import os
import numpy as np
from src.schemas import Quote, QuoteLineItem, QuoteLineStatus
from src.cost_router import TIER_1_MODEL, TIER_2_MODEL, simulate_openai_cost

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import pandas as pd
from pathlib import Path

from src.extract import extract_items
from src.hybrid_search import HybridSearcher
from src.rerank import Reranker

METADATA_PATH = Path("data/catalog_metadata.csv")
CONFIDENCE_THRESHOLD = 5.0  # placeholder; tune via eval harness in Phase 7

# in src/pipeline.py

def _to_native(value):
    """Convert numpy/pandas scalar types to native Python types for JSON serialization."""
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    return value

def _sanitize_dict(d: dict) -> dict:
    return {k: _to_native(v) for k, v in d.items()}

class QuotationPipeline:
    def __init__(self):
        self.searcher = HybridSearcher()
        self.reranker = Reranker()
        self.catalog = pd.read_csv(METADATA_PATH)

    def _lookup_pricing(self, item_no) -> dict:
        row = self.catalog[self.catalog["Item No"] == item_no]
        if row.empty:
            return {}
        row = row.iloc[0]
        return {
            "category": row.get("Category", ""),
            "brand": row.get("Brand", ""),
            "description": row.get("Item Description", ""),
            "unit_cost": row.get("Unit Cost", None),
            "b2b_selling_price": row.get("B2B Selling Price", None),
        }

    def _resolve_price(self, pricing: dict):
        """Fallback chain: B2B Selling Price -> Unit Cost. Flags if both are missing/zero."""
        for key in ("b2b_selling_price", "unit_cost"):
            val = pricing.get(key)
            if pd.notna(val) and val not in (0, 0.0):
                return val, key
        return None, None

   

# inside generate_quote(), replace the extraction call and add escalation + cost tracking:
    def generate_quote(self, email_text: str, customer_email: str = None) -> Quote:
        extracted, usage = extract_items(email_text, model=TIER_1_MODEL)
        total_simulated_cost = simulate_openai_cost(usage["prompt_tokens"], usage["completion_tokens"])
        tier_log = [{"stage": "initial_extraction", "model": TIER_1_MODEL, **usage}]

        line_items = []

        for entry in extracted:
            query = entry["item"]
            quantity = entry["quantity"]
            brand_mentioned = entry["brand_mentioned"]

            candidates = self.searcher.search(query, top_k=25)

            if not candidates:
                line_items.append(QuoteLineItem(requested_item=query, quantity=quantity, status=QuoteLineStatus.NO_MATCH_FOUND))
                continue

            top_matches = self.reranker.rerank(query, candidates, top_k=1, brand_mentioned=brand_mentioned)
            best_match = top_matches[0]

            # ESCALATION: if confidence is low, try re-extracting just this item
            # with the more capable tier-2 model, then retry retrieval.
            if best_match["cross_encoder_score"] < CONFIDENCE_THRESHOLD:
                refined, escalation_usage = extract_items(
                    f"Customer wrote: '{query}'. Expand this into a clearer, more specific product description.",
                    model=TIER_2_MODEL,
                )
                total_simulated_cost += simulate_openai_cost(escalation_usage["prompt_tokens"], escalation_usage["completion_tokens"])
                tier_log.append({"stage": "escalation_retry", "original_query": query, "model": TIER_2_MODEL, **escalation_usage})

                if refined:
                    retry_query = refined[0]["item"]
                    retry_candidates = self.searcher.search(retry_query, top_k=25)
                    if retry_candidates:
                        retry_matches = self.reranker.rerank(retry_query, retry_candidates, top_k=1, brand_mentioned=brand_mentioned)
                        if retry_matches[0]["cross_encoder_score"] > best_match["cross_encoder_score"]:
                            best_match = retry_matches[0]  # only use the retry if it's actually better

                if best_match["cross_encoder_score"] < CONFIDENCE_THRESHOLD:
                    line_items.append(QuoteLineItem(
                        requested_item=query, quantity=quantity, status=QuoteLineStatus.LOW_CONFIDENCE_NEEDS_REVIEW,
                        best_guess_item_no=int(best_match["item_no"]), best_guess_description=best_match["text"],
                        cross_encoder_score=best_match["cross_encoder_score"],
                    ))
                    continue

            pricing = self._lookup_pricing(best_match["item_no"])
            unit_price, price_source = self._resolve_price(pricing)

            line_items.append(QuoteLineItem(
                requested_item=query, quantity=quantity, brand_mentioned=brand_mentioned,
                matched_item_no=int(best_match["item_no"]), matched_description=pricing.get("description", best_match["text"]),
                matched_brand=pricing.get("brand", best_match.get("brand")), cross_encoder_score=best_match["cross_encoder_score"],
                unit_price=unit_price, price_source=price_source,
                total_price=round(unit_price * quantity, 2) if unit_price else None,
                status=QuoteLineStatus.MATCHED if unit_price else QuoteLineStatus.MATCHED_NO_PRICE,
            ))

        quote = Quote(customer_email=customer_email, line_items=line_items)
        quote = quote.compute_totals()

        print(f"[cost-router] simulated OpenAI-equivalent cost: ${total_simulated_cost:.6f} | actual cost: $0.00 (free-tier Groq)")
        print(f"[cost-router] tier usage: {tier_log}")

        return quote

    

# # inside QuotationPipeline.generate_quote(...), replace the dict-building with:

#     def generate_quote(self, email_text: str, customer_email: str = None) -> Quote:
#         extracted = extract_items(email_text)
#         line_items = []

#         for entry in extracted:
#             query = entry["item"]
#             quantity = entry["quantity"]
#             brand_mentioned = entry["brand_mentioned"]

#             candidates = self.searcher.search(query, top_k=25)

#             if not candidates:
#                 line_items.append(QuoteLineItem(
#                     requested_item=query,
#                     quantity=quantity,
#                     status=QuoteLineStatus.NO_MATCH_FOUND,
#                 ))
#                 continue

#             top_matches = self.reranker.rerank(query, candidates, top_k=1, brand_mentioned=brand_mentioned)
#             best_match = top_matches[0]

#             if best_match["cross_encoder_score"] < CONFIDENCE_THRESHOLD:
#                 line_items.append(QuoteLineItem(
#                     requested_item=query,
#                     quantity=quantity,
#                     status=QuoteLineStatus.LOW_CONFIDENCE_NEEDS_REVIEW,
#                     best_guess_item_no=int(best_match["item_no"]),
#                     best_guess_description=best_match["text"],
#                     cross_encoder_score=best_match["cross_encoder_score"],
#                 ))
#                 continue

#             pricing = self._lookup_pricing(best_match["item_no"])
#             unit_price, price_source = self._resolve_price(pricing)

#             line_items.append(QuoteLineItem(
#                 requested_item=query,
#                 quantity=quantity,
#                 brand_mentioned=brand_mentioned,
#                 matched_item_no=int(best_match["item_no"]),
#                 matched_description=pricing.get("description", best_match["text"]),
#                 matched_brand=pricing.get("brand", best_match.get("brand")),
#                 cross_encoder_score=best_match["cross_encoder_score"],
#                 unit_price=unit_price,
#                 price_source=price_source,
#                 total_price=roudnd(unit_price * quantity, 2) if unit_price else None,
#                 status=QuoteLineStatus.MATCHED if unit_price else QuoteLineStatus.MATCHED_NO_PRICE,
#             ))

#         quote = Quote(customer_email=customer_email, line_items=line_items)
#         return quote.compute_totals()


def quote_to_dataframe(quote: Quote) -> pd.DataFrame:
    """Table view of the quote — one row per line item."""
    rows = []
    for line in quote.line_items:
        rows.append({
            "Requested Item": line.requested_item,
            "Qty": line.quantity,
            "Status": line.status.value,
            "Matched Item No": line.matched_item_no or line.best_guess_item_no or "",
            "Matched Description": line.matched_description or line.best_guess_description or "",
            "Brand": line.matched_brand or "",
            "Confidence": line.cross_encoder_score or "",
            "Unit Price": line.unit_price or "",
            "Price Source": line.price_source or "",
            "Total": line.total_price or "",
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    test_email = """
    Hi, we need the following for our new office:
    - 5 office chairs
    - 3 Fevistik glue sticks
    - 2 Polaris hoodies in black, size L
    - 10 A4 notebooks (VJ Interior brand if available)
    """

    pipeline = QuotationPipeline()
    quote = pipeline.generate_quote(test_email)

    df = quote_to_dataframe(quote)
    pd.set_option("display.max_colwidth", 40)
    print(df.to_string(index=False))

    print(f"\nGRAND TOTAL (matched, priced items only): {quote.grand_total}")

    needs_review = [l for l in quote.line_items if l.status != "MATCHED"]
    if needs_review:
        print(f"\n⚠ {len(needs_review)} line(s) need manual review before sending this quote.")