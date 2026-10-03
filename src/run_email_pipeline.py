import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

import re
from src.gmail_reader import get_unread_order_emails, get_gmail_service
from src.gmail_sender import send_email_reply
from src.pipeline import QuotationPipeline
from src.quote_formatter import format_quote_as_email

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

        # Extraction-based safety net: if the LLM finds nothing resembling
        # an order, don't send a quote reply at all.
        extracted = extract_items(email["body"])
        if not extracted:
            print("Skipped: no items extracted, not treating as an order.")
            continue

        quote_lines = pipeline.generate_quote(email["body"])
        reply_body = format_quote_as_email(quote_lines)

        sender_address = extract_sender_email(email["sender"])
        if is_unreplyable_address(sender_address):
            print(f"Skipped: {sender_address} looks like a no-reply address, cannot send there.")
            continue
        send_email_reply(
            to_address=sender_address,
            subject=email["subject"],
            body_text=reply_body,
        )
        print(f"Reply sent to {sender_address}")

        mark_as_read(service, email["id"])
        print("Marked as read.")

if __name__ == "__main__":
    run()