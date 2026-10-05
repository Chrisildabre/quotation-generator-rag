# import os
# from google.auth.transport.requests import Request
# from google.oauth2.credentials import Credentials
# from google_auth_oauthlib.flow import InstalledAppFlow

# SCOPES = [
#     "https://www.googleapis.com/auth/gmail.readonly",
#     "https://www.googleapis.com/auth/gmail.send",
#     "https://www.googleapis.com/auth/gmail.modify",

# ]

# CREDENTIALS_PATH = "credentials.json"
# TOKEN_PATH = "token.json"

# def get_gmail_credentials():
#     creds = None
#     if os.path.exists(TOKEN_PATH):
#         creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

#     if not creds or not creds.valid:
#         if creds and creds.expired and creds.refresh_token:
#             creds.refresh(Request())
#         else:
#             flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
#             creds = flow.run_local_server(port=0)

#         with open(TOKEN_PATH, "w") as token_file:
#             token_file.write(creds.to_json())

#     return creds


# if __name__ == "__main__":
#     creds = get_gmail_credentials()
#     print("Authorized successfully. Token saved to", TOKEN_PATH)


import os
import json
import boto3
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]

CREDENTIALS_PATH = "credentials.json"
TOKEN_PATH = "token.json"
SECRET_NAME = "quotation-generator/gmail-token"

RUNNING_IN_LAMBDA = os.environ.get("AWS_LAMBDA_FUNCTION_NAME") is not None


def _get_token_from_secrets_manager() -> dict:
    client = boto3.client("secretsmanager", region_name="us-east-1")
    response = client.get_secret_value(SecretId=SECRET_NAME)
    return json.loads(response["SecretString"])


def _save_token_to_secrets_manager(creds: Credentials):
    client = boto3.client("secretsmanager", region_name="us-east-1")
    client.put_secret_value(SecretId=SECRET_NAME, SecretString=creds.to_json())


def get_gmail_credentials():
    if RUNNING_IN_LAMBDA:
        token_data = _get_token_from_secrets_manager()
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)

        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            _save_token_to_secrets_manager(creds)  # keep the secret fresh for next time

        return creds

    # Local development path — unchanged from before
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w") as token_file:
            token_file.write(creds.to_json())

    return creds