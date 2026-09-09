from src.gmail_auth import get_gmail_credentials
from googleapiclient.discovery import build

creds = get_gmail_credentials()
service = build("gmail", "v1", credentials=creds)

profile = service.users().getProfile(userId="me").execute()
print("Authenticated as:", profile["emailAddress"])