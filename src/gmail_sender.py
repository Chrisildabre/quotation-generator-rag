import base64
from email.mime.text import MIMEText
from src.gmail_reader import get_gmail_service

def send_email_reply(to_address: str, subject: str, body_text: str, thread_id: str = None):
    """
    Sends a plain-text email via the Gmail API. If thread_id is provided,
    the reply is attached to that thread so it shows up as a reply in
    Gmail's UI instead of a brand-new, disconnected email.
    """
    service = get_gmail_service()

    message = MIMEText(body_text)
    message["to"] = to_address
    message["subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    body = {"raw": raw_message}
    if thread_id:
        body["threadId"] = thread_id

    sent = service.users().messages().send(userId="me", body=body).execute()
    return sent


if __name__ == "__main__":
    # Quick manual test — sends yourself a test email
    result = send_email_reply(
        to_address="chrisildabre@gmail.com",  # replace with your own test address
        subject="Test quote reply",
        body_text="This is a test of the Gmail send functionality.",
    )
    print("Sent. Message ID:", result["id"])