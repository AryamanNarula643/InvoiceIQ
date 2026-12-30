from database import SessionLocal
from models import Vendor, PurchaseOrder


def seed_demo_data():
    db = SessionLocal()

    try:
        # Create demo vendor if it does not already exist.
        vendor = db.query(Vendor).filter(
            Vendor.vendor_name == "ABC Technologies Pvt. Ltd."
        ).first()

        if vendor is None:
            vendor = Vendor(
                vendor_name="ABC Technologies Pvt. Ltd.",
                email="accounts@abc-tech.example",
                is_active=True
            )
            db.add(vendor)
            db.flush()

        # Create demo purchase order if it does not already exist.
        purchase_order = db.query(PurchaseOrder).filter(
            PurchaseOrder.po_number == "PO-2026-001"
        ).first()

        if purchase_order is None:
            purchase_order = PurchaseOrder(
                po_number="PO-2026-001",
                vendor_id=vendor.id,
                po_amount=99000,
                status="approved"
            )
            db.add(purchase_order)

        db.commit()

        print("InvoiceIQ demo data initialised successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
