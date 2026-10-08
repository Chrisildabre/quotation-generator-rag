import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import re
from src.gmail_reader import get_unread_order_emails, get_gmail_service
from src.gmail_sender import send_email_reply
from src.pipeline import QuotationPipeline
from src.router import classify_email
from src.customer_history import is_repeat_customer, get_past_orders, record_order
from src.quote_formatter import format_quote_as_email
# run_email_pipeline.py
from src.cost_router import TIER_1_MODEL


def extract_sender_email(from_header: str) -> str:
    """'Chrisil Dabre <chrisildabre@gmail.com>' -> 'chrisildabre@gmail.com'"""
    match = re.search(r"<([^>]+)>", from_header)
    return match.group(1) if match else from_header.strip()

def mark_as_read(service, message_id: str):
    service.users().messages().modify(
        userId="me", id=message_id, body={"removeLabelIds": ["UNREAD"]}
    ).execute()

from src.extract import extract_items

SKIP_KEYWORDS = ["unsubscribe", "portfolio disclosure", "market review", "newsletter", "no-reply", "donotreply", "noresponse"]

def looks_like_spam_or_notification(email: dict) -> bool:
    combined = (email["subject"] + " " + email["sender"]).lower()
    return any(keyword in combined for keyword in SKIP_KEYWORDS)

NEVER_REPLY_PATTERNS = ["no-reply", "noreply", "donotreply", "mailer-daemon", "do-not-reply"]

def is_unreplyable_address(address: str) -> bool:
    address_lower = address.lower()
    return any(p in address_lower for p in NEVER_REPLY_PATTERNS)

def run():
    pipeline = QuotationPipeline()
    service = get_gmail_service()
    emails = get_unread_order_emails(max_results=2)

    print(f"Processing {len(emails)} unread email(s)...")

    for email in emails:
        print(f"\n--- {email['subject']} from {email['sender']} ---")

        if not email["body"].strip():
            print("Skipped: empty body.")
            continue

        if looks_like_spam_or_notification(email):
            print("Skipped: looks like a notification/newsletter, not an order.")
            continue

        sender_address = extract_sender_email(email["sender"])
        if is_unreplyable_address(sender_address):
            print(f"Skipped: {sender_address} looks like a no-reply address, cannot send there.")
            continue

        # NEW: classify before doing any extraction/retrieval work
        classification = classify_email(email["body"])
        print(f"Classification: {classification['category']} ({classification['reason']})")

        if classification["category"] == "needs_clarification":
            reply_body = (
                f"Thanks for reaching out — could you clarify your order? "
                f"({classification['reason']})\n\n"
                f"Please include the specific items and quantities you'd like to order."
            )
            send_email_reply(
                to_address=sender_address,
                subject=email["subject"],
                body_text=reply_body,
            )
            print(f"Clarification request sent to {sender_address}")
            mark_as_read(service, email["id"])
            print("Marked as read.")
            continue

        # Extraction-based safety net: if the LLM finds nothing resembling
        # an order, don't send a quote reply at all.
        extracted, _ = extract_items(email["body"], model=TIER_1_MODEL)
        if not extracted:
            print("Skipped: no items extracted, not treating as an order.")
            continue

        # NEW: check repeat-customer status before generating the quote
        repeat = is_repeat_customer(sender_address)
        if repeat:
            print(f"Repeat customer detected: {sender_address}")

        quote = pipeline.generate_quote(email["body"], customer_email=sender_address)
        reply_body = format_quote_as_email(quote)

        if repeat:
            past = get_past_orders(sender_address)
            reply_body += f"\n\n(Note: returning customer — {len(past)} prior order(s) on file.)"

        send_email_reply(
            to_address=sender_address,
            subject=email["subject"],
            body_text=reply_body,
        )
        print(f"Reply sent to {sender_address}")

        # NEW: record this order for future repeat-customer detection
        record_order(sender_address, email["body"])

        mark_as_read(service, email["id"])
        print("Marked as read.")

if __name__ == "__main__":
    run()