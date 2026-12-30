
from schemas import InvoiceData

invoice = InvoiceData(
    vendor_name="ABC Technologies",
    invoice_number="INV-2026-001",
    invoice_date="2026-12-25",
    due_date="2027-01-25",
    subtotal=90000,
    tax=9000,
    total_amount=99000,
    currency="INR"
)

print(invoice.model_dump())
