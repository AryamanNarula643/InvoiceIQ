from database import SessionLocal
from schemas import InvoiceData
from services.rules_engine import evaluate_invoice


db = SessionLocal()

try:
    # Create test invoice data
    invoice = InvoiceData(
        vendor_name="ABC Technologies Pvt. Ltd.",
        invoice_number="INV-2026-002",
        po_number="PO-2026-001",
        invoice_date="2026-12-25",
        due_date="2027-01-24",
        subtotal=90000,
        tax=9000,
        total_amount=99000,
        currency="INR"
    )

    result = evaluate_invoice(db, invoice)

    print("\nINVOICE DECISION")
    print("-------------------------")

    print("Decision:", result["decision"])
    print("Reason:", result["reason"])

    print("\nValidation Checks:")

    for check in result["checks"]:
        print(check["check"], ":", check["status"])

finally:
    db.close()