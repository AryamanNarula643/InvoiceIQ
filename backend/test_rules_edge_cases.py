from database import SessionLocal
from schemas import InvoiceData
from services.rules_engine import evaluate_invoice


db = SessionLocal()


def create_invoice(
    invoice_number,
    vendor_name="ABC Technologies Pvt. Ltd.",
    po_number="PO-2026-001",
    total_amount=99000
):
    return InvoiceData(
        vendor_name=vendor_name,
        invoice_number=invoice_number,
        po_number=po_number,
        invoice_date="2026-12-25",
        subtotal=total_amount / 1.1,
        tax=total_amount - (total_amount / 1.1),
        total_amount=total_amount,
        currency="INR"
    )


try:
    test_cases = [
        (
            "Unknown Vendor",
            create_invoice(
                "INV-TEST-101",
                vendor_name="Unknown Technologies"
            ),
            "MANUAL_REVIEW"
        ),
        (
            "Missing PO Number",
            create_invoice(
                "INV-TEST-102",
                po_number=None
            ),
            "MANUAL_REVIEW"
        ),
        (
            "Amount Mismatch",
            create_invoice(
                "INV-TEST-103",
                total_amount=110000
            ),
            "MANUAL_REVIEW"
        )
    ]

    for name, invoice, expected in test_cases:

        result = evaluate_invoice(db, invoice)

        print("\nTest:", name)
        print("Expected:", expected)
        print("Actual:", result["decision"])
        print("Result:", "PASS" if result["decision"] == expected else "FAIL")

finally:
    db.close()