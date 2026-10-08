import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
# MODEL_NAME = "llama-3.3-70b-versatile"  # free tier, strong for structured extraction
MODEL_NAME = "openai/gpt-oss-120b"  # Groq deprecated the llama-3.3-70b-versatile model
EXTRACTION_PROMPT = """You are an AI that extracts ordered items from a customer's email.

For each distinct item mentioned, extract:
- "item": the FULL item description as the customer wrote it, including brand name, color, size, or any other descriptive detail they mentioned. Do NOT shorten or generalize it. Only clean up filler words like "we need" or "please send".
- "quantity": an integer. If not specified, use 1.
- "brand_mentioned": true if the customer explicitly named a brand, false if they only described the item generically (e.g. "office chair" -> false, "VJ Interior chair" -> true)

Examples:
- "5 Fevistik glue sticks" -> {{"item": "Fevistik glue sticks", "quantity": 5, "brand_mentioned": true}}
- "3 office chairs" -> {{"item": "office chairs", "quantity": 3, "brand_mentioned": false}}
- "2 Polaris hoodies in black, size L" -> {{"item": "Polaris hoodies black size L", "quantity": 2, "brand_mentioned": true}}

Return ONLY a strict JSON array, no other text, no markdown fences, in this exact format:
[{{"item": "...", "quantity": X, "brand_mentioned": true or false}}]

Email:
{email_text}
"""

# def extract_items(email_text: str) -> list[dict]:
#     completion = client.chat.completions.create(
#         model=MODEL_NAME,
#         messages=[
#             {"role": "system", "content": "You are a precise item extraction assistant. You only output valid JSON."},
#             {"role": "user", "content": EXTRACTION_PROMPT.format(email_text=email_text)},
#         ],
#         temperature=0.1,
#     )

#     raw = completion.choices[0].message.content.strip()

#     # Defensive cleanup: some models wrap JSON in markdown fences despite instructions not to
#     if raw.startswith("```"):
#         raw = raw.strip("`")
#         raw = raw.replace("json", "", 1).strip()

#     try:
#         return json.loads(raw)
#     except json.JSONDecodeError as e:
#         raise ValueError(f"Model did not return valid JSON. Raw output:\n{raw}") from e



def extract_items(email_text: str, model: str = None) -> tuple[list[dict], dict]:
    """Returns (extracted_items, usage_info). usage_info has prompt_tokens,
    completion_tokens, and model — used for cost-tier logging."""
    model_to_use = model or MODEL_NAME

    completion = client.chat.completions.create(
        model=model_to_use,
        messages=[
            {"role": "system", "content": "You are a precise item extraction assistant. You only output valid JSON."},
            {"role": "user", "content": EXTRACTION_PROMPT.format(email_text=email_text)},
        ],
        temperature=0.1,
    )

    raw = completion.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw.replace("json", "", 1).strip()

    usage_info = {
        "model": model_to_use,
        "prompt_tokens": completion.usage.prompt_tokens,
        "completion_tokens": completion.usage.completion_tokens,
    }

    try:
        return json.loads(raw), usage_info
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON. Raw output:\n{raw}") from e

if __name__ == "__main__":
    test_email = """
    Hi, we need the following for our new office:
    - 5 office chairs vj 
    - 3 glue sticks
    - 2 Polaris hoodies in black, size L
    - 10 A4 notebooks (VJ Interior brand if available)
    pencils 5 any company
    and also we would love to have 5 tissue boxes
    """

    items = extract_items(test_email)
    for item in items:
        print(item)