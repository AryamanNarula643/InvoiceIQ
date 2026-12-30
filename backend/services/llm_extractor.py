
import re
import requests

from datetime import datetime
from schemas import InvoiceData


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3.5:4b"


def extract_labelled_value(text: str, label_pattern: str):
    """
    Extract a value appearing beside a label or
    on the immediately following non-empty line.
    """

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

        # Check the next non-empty line
        for next_line in lines[index + 1:]:
            next_line = next_line.strip()

            if next_line:
                return next_line

    return None


def extract_invoice_data(extracted_text: str) -> InvoiceData:

    prompt = f"""
    You are an invoice data extraction assistant.

    Extract these fields from the invoice:

    - vendor_name
    - invoice_number
    - po_number
    - invoice_date
    - due_date
    - subtotal
    - tax
    - total_amount
    - currency

    Important instructions:

    1. Purchase Order Number or PO Number represents po_number.
    2. Due Date represents due_date.
    3. Check values appearing on the line immediately
       below a field label.
    4. Extract only explicitly available information.
    5. Never invent missing values.
    6. Use YYYY-MM-DD for dates.
    7. Use numbers for monetary amounts.
    8. Return null for unavailable optional fields.
    9. Return only JSON matching the required fields.

    Invoice text:

    {extracted_text}
    """

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL_NAME,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "think": False,
            "options": {
                "temperature": 0,
                "num_predict": 800
            }
        },
        timeout=600
    )

    response.raise_for_status()

    result = response.json()

    raw_response = result.get("response", "").strip()

    # Diagnostic logging if Qwen returns an empty response
    if not raw_response:

        print("\n========== EMPTY QWEN RESPONSE ==========")
        print("Ollama response:", result)
        print("Done:", result.get("done"))
        print("Done reason:", result.get("done_reason"))
        print("Total duration:", result.get("total_duration"))
        print("Prompt tokens:", result.get("prompt_eval_count"))
        print("Generated tokens:", result.get("eval_count"))
        print("=========================================\n")

        raise ValueError(
            f"Qwen returned an empty response. "
            f"Done reason: {result.get('done_reason')}"
        )

    # Validate the extracted JSON using Pydantic
    invoice_data = InvoiceData.model_validate_json(
        raw_response
    )

    # Fallback: Extract missing PO number directly from PDF text
    if not invoice_data.po_number:

        po_number = extract_labelled_value(
            extracted_text,
            r"purchase\s+order\s+(?:number|no\.?|#)|po\s+(?:number|no\.?|#)"
        )

        if po_number:
            invoice_data.po_number = po_number

    # Fallback: Extract missing due date directly from PDF text
    if not invoice_data.due_date:

        due_date = extract_labelled_value(
            extracted_text,
            r"due\s+date"
        )

        if due_date:
            try:
                invoice_data.due_date = datetime.strptime(
                    due_date.strip(),
                    "%Y-%m-%d"
                ).date()

            except ValueError:
                pass

    return invoice_data
