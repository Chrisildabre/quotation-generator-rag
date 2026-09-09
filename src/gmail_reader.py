import base64
from src.gmail_auth import get_gmail_credentials
from googleapiclient.discovery import build

def get_gmail_service():
    creds = get_gmail_credentials()
    return build("gmail", "v1", credentials=creds)

def get_unread_order_emails(max_results: int = 10):
    """
    Fetches unread emails from the inbox. Returns a list of dicts with
    id, sender, subject, and plain-text body — ready to feed into
    QuotationPipeline.generate_quote().
    """
    service = get_gmail_service()

    results = service.users().messages().list(
        userId="me", labelIds=["INBOX", "UNREAD"], maxResults=max_results
    ).execute()

    messages = results.get("messages", [])
    emails = []

    for msg_ref in messages:
        msg = service.users().messages().get(
            userId="me", id=msg_ref["id"], format="full"
        ).execute()

        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        body = _extract_plain_text_body(msg["payload"])

        emails.append({
            "id": msg["id"],
            "sender": headers.get("From", ""),
            "subject": headers.get("Subject", ""),
            "body": body,
        })

    return emails


def _extract_plain_text_body(payload) -> str:
    """
    Gmail messages can be structured as a single body OR nested multipart
    (plain text + HTML + attachments). This walks the structure looking
    specifically for the plain-text part, since that's what we want to
    feed to the extraction LLM — not raw HTML markup.
    """
    if payload.get("mimeType") == "text/plain" and "data" in payload.get("body", {}):
        return _decode_body(payload["body"]["data"])

    for part in payload.get("parts", []):
        result = _extract_plain_text_body(part)
        if result:
            return result

    return ""


def _decode_body(data: str) -> str:
    decoded_bytes = base64.urlsafe_b64decode(data)
    return decoded_bytes.decode("utf-8", errors="replace")


if __name__ == "__main__":
    emails = get_unread_order_emails(max_results=5)
    print(f"Found {len(emails)} unread email(s)\n")
    for e in emails:
        print(f"From: {e['sender']}")
        print(f"Subject: {e['subject']}")
        print(f"Body preview: {e['body'][:200]}")
        print("-" * 60)