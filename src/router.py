import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import json
from dotenv import load_dotenv
from groq import Groq
from src.cost_router import TIER_1_MODEL


load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
# MODEL_NAME = "openai/gpt-oss-120b"
MODEL_NAME = TIER_1_MODEL

CLASSIFY_PROMPT = """You are classifying a customer email for a B2B stationery/office supplies order system.

Classify this email into exactly one category:
- "straightforward": a clear order request with identifiable items, even if informally worded.
- "needs_clarification": the email is ambiguous, contradictory, or missing critical information needed to quote it (e.g. no items mentioned at all, or a question rather than an order).

Return ONLY a JSON object, no other text:
{{"category": "straightforward" or "needs_clarification", "reason": "one short phrase"}}

Email:
{email_text}
"""

def classify_email(email_text: str) -> dict:
    completion = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a precise email classification assistant. You only output valid JSON."},
            {"role": "user", "content": CLASSIFY_PROMPT.format(email_text=email_text)},
        ],
        temperature=0.1,
    )
    raw = completion.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.strip("`").replace("json", "", 1).strip()
    return json.loads(raw)


if __name__ == "__main__":
    test_cases = [
        "Hi, we need 3 Fevistik glue sticks and 5 office chairs.",
        "Hey, following up on our conversation last week, any update?",
        "Can you send me a catalog?",
    ]
    for email in test_cases:
        result = classify_email(email)
        print(f"'{email[:50]}...' -> {result}")