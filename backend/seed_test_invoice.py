from datetime import date

from database import SessionLocal
from models import Invoice, Vendor, PurchaseOrder

db = SessionLocal()

try:
    vendor = db.query(Vendor).filter(
        Vendor.vendor_name == "ABC Technologies Pvt. Ltd."
    ).first()

    po = db.query(PurchaseOrder).filter(
        PurchaseOrder.po_number == "PO-2026-001"
    ).first()

    if vendor is None:
        print("Vendor not found!")
    elif po is None:
        print("Purchase order not found!")
    else:
        existing = db.query(Invoice).filter(
            Invoice.vendor_id == vendor.id,
            Invoice.invoice_number == "INV-2026-001"
        ).first()

        if existing is None:
            invoice = Invoice(
                vendor_id=vendor.id,
                purchase_order_id=po.id,
                invoice_number="INV-2026-001",
                invoice_date=date(2026, 12, 25),
                due_date=date(2027, 1, 24),
                subtotal=90000,
                tax=9000,
                total_amount=99000,
                currency="INR",
                status="approved"
            )

            db.add(invoice)
            db.commit()

            print("Previously processed invoice inserted!")

        else:
            print("Invoice already exists!")

finally:
    db.close()