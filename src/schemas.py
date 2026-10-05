from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class QuoteLineStatus(str, Enum):
    MATCHED = "MATCHED"
    MATCHED_NO_PRICE = "MATCHED_NO_PRICE"
    LOW_CONFIDENCE_NEEDS_REVIEW = "LOW_CONFIDENCE_NEEDS_REVIEW"
    NO_MATCH_FOUND = "NO_MATCH_FOUND"


class QuoteLineItem(BaseModel):
    requested_item: str
    quantity: int = Field(gt=0)
    status: QuoteLineStatus

    brand_mentioned: Optional[bool] = None

    matched_item_no: Optional[int] = None
    matched_description: Optional[str] = None
    matched_brand: Optional[str] = None
    cross_encoder_score: Optional[float] = None

    unit_price: Optional[float] = None
    price_source: Optional[str] = None
    total_price: Optional[float] = None

    # Only populated for LOW_CONFIDENCE_NEEDS_REVIEW lines
    best_guess_item_no: Optional[int] = None
    best_guess_description: Optional[str] = None


class Quote(BaseModel):
    customer_email: Optional[str] = None
    line_items: list[QuoteLineItem]
    grand_total: float = 0.0
    requires_review: bool = False

    def compute_totals(self):
        """Derive grand_total and requires_review from the line items themselves,
        rather than trusting the caller to pass them in correctly."""
        self.grand_total = round(
            sum(
                line.total_price for line in self.line_items
                if line.status == QuoteLineStatus.MATCHED and line.total_price
            ),
            2,
        )
        self.requires_review = any(
            line.status != QuoteLineStatus.MATCHED for line in self.line_items
        )
        return self