import os
import re
import requests

from datetime import datetime
from schemas import InvoiceData


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/generate"
)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


def extract_labelled_value(text: str, label_pattern: str):
    lines = text.splitlines()

    for index, line in enumerate(lines):
        match = re.search(
            rf"(?:{label_pattern})\s*[:#\-]?\s*(.*)$",
            line,
            re.IGNORECASE
        )

        if not match:
            continue

        value = match.group(1).strip()

        if value:
            return value.strip(" :#-")

        for next_line in lines[index + 1:]:
            next_line = next_line.strip()
            if next_line:
                return next_line

    return None


def build_prompt(extracted_text: str) -> str:
    return f"""
You are an invoice data extraction assistant.

Extract these fields:
- vendor_name
- invoice_number
- po_number
- invoice_date
- due_date
- subtotal
- tax
- total_amount
- currency

Rules:
1. Purchase Order Number or PO Number represents po_number.
2. Due Date represents due_date.
3. Check values appearing immediately below field labels.
4. Extract only information explicitly present in the invoice.
5. Never invent missing values.
6. Use YYYY-MM-DD for dates.
7. Use numbers for monetary amounts.
8. Use null for unavailable optional fields.
9. Return only a JSON object with these fields.

Invoice text:
{extracted_text}
"""


def extract_with_groq(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not configured on the server."
        )

    response = requests.post(
        GROQ_API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": GROQ_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Extract invoice fields accurately. "
                        "Return only valid JSON. Never invent values."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
            "max_completion_tokens": 1000
        },
        timeout=90
    )

    response.raise_for_status()

    content = (
        response.json()
        .get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
        .strip()
    )

    if not content:
        raise ValueError("The hosted AI model returned an empty response.")

    return content


def extract_with_ollama(prompt: str) -> str:
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "think": False,
            "options": {
                "temperature": 0,
                "num_predict": 1000
            }
        },
        timeout=600
    )

    response.raise_for_status()

    content = response.json().get("response", "").strip()

    if not content:
        raise ValueError("Ollama returned an empty response.")

    return content


def extract_invoice_data(extracted_text: str) -> InvoiceData:
    prompt = build_prompt(extracted_text)

    if os.getenv("GROQ_API_KEY"):
        raw_response = extract_with_groq(prompt)
    else:
        raw_response = extract_with_ollama(prompt)

    invoice_data = InvoiceData.model_validate_json(raw_response)

    if not invoice_data.po_number:
        po_number = extract_labelled_value(
            extracted_text,
            r"purchase\s+order\s+(?:number|no\.?|#)|po\s+(?:number|no\.?|#)"
        )
        if po_number:
            invoice_data.po_number = po_number

    if not invoice_data.due_date:
        due_date = extract_labelled_value(extracted_text, r"due\s+date")
        if due_date:
            try:
                invoice_data.due_date = datetime.strptime(
                    due_date.strip(),
                    "%Y-%m-%d"
                ).date()
            except ValueError:
                pass

    return invoice_data