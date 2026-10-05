# src/quote_formatter.py

# def format_quote_as_email(quote_lines: list[dict]) -> str:
#     lines = ["Thank you for your order. Here is your quotation:\n"]
#     grand_total = 0.0
#     needs_review = []

#     for line in quote_lines:
#         if line["status"] == "MATCHED":
#             lines.append(
#                 f"- {line['matched_description']} "
#                 f"(Qty: {line['quantity']}) — "
#                 f"₹{line['unit_price']:.2f} each — "
#                 f"Total: ₹{line['total_price']:.2f}"
#             )
#             grand_total += line["total_price"]
#         else:
#             needs_review.append(line["requested_item"])

#     lines.append(f"\nGrand Total: ₹{grand_total:.2f}")

#     if needs_review:
#         lines.append(
#             "\nNote: the following requested items could not be automatically "
#             "matched with confidence and are being reviewed by our team:"
#         )
#         for item in needs_review:
#             lines.append(f"  - {item}")

#     lines.append("\nWe will follow up shortly on any items requiring review. "
#                   "Thank you for your business.")

#     return "\n".join(lines)



# quote_formatter.py — change line["status"] style access to line.status, etc.
def format_quote_as_email(quote) -> str:
    lines = ["Thank you for your order. Here is your quotation:\n"]

    for line in quote.line_items:
        if line.status == "MATCHED":
            lines.append(
                f"- {line.matched_description} "
                f"(Qty: {line.quantity}) — "
                f"₹{line.unit_price:.2f} each — "
                f"Total: ₹{line.total_price:.2f}"
            )
        else:
            lines.append(f"  [Needs review] {line.requested_item}")

    lines.append(f"\nGrand Total: ₹{quote.grand_total:.2f}")
    if quote.requires_review:
        lines.append("\nSome items need manual review before this quote is finalized.")

    return "\n".join(lines)