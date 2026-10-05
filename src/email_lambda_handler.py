# src/email_lambda_handler.py
from src.run_email_pipeline import run

def handler(event, context):
    run()
    return {"statusCode": 200, "body": "Email check complete"}