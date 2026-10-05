# src/api.py
import os
from src.schemas import Quote

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["OMP_NUM_THREADS"] = "1"

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.pipeline import QuotationPipeline, quote_to_dataframe

app = FastAPI(title="Quotation Generator API")

# Needed so a React dev server (different port) can call this API locally
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000","http://localhost:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = QuotationPipeline()  # loaded ONCE at startup, not per-request

class EmailInput(BaseModel):
    email_text: str



@app.post("/generate-quote", response_model=Quote)
async def generate_quote(input_data: EmailInput):
    return pipeline.generate_quote(input_data.email_text)

@app.get("/health")
async def health():
    return {"status": "ok"}