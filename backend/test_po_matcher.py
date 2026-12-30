from database import SessionLocal
from models import PurchaseOrder, Vendor
from services.po_matcher import match_purchase_order


db = SessionLocal()

try:
    # Find our existing vendor
    vendor = db.query(Vendor).filter(
        Vendor.vendor_name == "ABC Technologies Pvt. Ltd."
    ).first()

    if vendor is None:
        raise Exception("Test vendor not found")

    # Check whether the test PO already exists
    po = db.query(PurchaseOrder).filter(
        PurchaseOrder.po_number == "PO-2026-001"
    ).first()

    if po is None:
        po = PurchaseOrder(
            po_number="PO-2026-001",
            vendor_id=vendor.id,
            po_amount=99000,
            status="approved"
        )

        db.add(po)
        db.commit()
        db.refresh(po)

        print("Test purchase order created!")

    # Test PO matching
    result = match_purchase_order(
        db=db,
        po_number="PO-2026-001",
        vendor_id=vendor.id,
        invoice_amount=99000
    )

    print("\nPO Matching Result:")
    print("Matched:", result["matched"])
    print("Message:", result["message"])

    if result["matched"]:
        print("PO Amount:", result["po_amount"])
        print("Invoice Amount:", result["invoice_amount"])
        print("Difference:", result["difference"])

finally:
    db.close()