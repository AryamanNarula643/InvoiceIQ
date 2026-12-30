from sqlalchemy.orm import Session

from models import PurchaseOrder, Vendor


# Allowed difference between invoice and PO amount
AMOUNT_TOLERANCE = 0.02


def match_purchase_order(
    db: Session,
    po_number: str,
    vendor_id: int,
    invoice_amount: float
):

    # Find the purchase order
    purchase_order = db.query(PurchaseOrder).filter(
        PurchaseOrder.po_number == po_number.strip()
    ).first()

    # Check whether PO exists
    if purchase_order is None:
        return {
            "matched": False,
            "message": "Purchase order not found"
        }

    # Check whether PO belongs to the invoice vendor
    if purchase_order.vendor_id != vendor_id:
        return {
            "matched": False,
            "message": "Purchase order belongs to a different vendor"
        }

    # Check whether PO is approved
    if purchase_order.status.lower() != "approved":
        return {
            "matched": False,
            "message": "Purchase order is not approved"
        }

    # Calculate amount difference
    difference = abs(
        invoice_amount - purchase_order.po_amount
    )

    allowed_difference = (
        purchase_order.po_amount * AMOUNT_TOLERANCE
    )

    # Compare invoice amount with PO amount
    if difference > allowed_difference:
        return {
            "matched": False,
            "message": "Invoice amount exceeds allowed PO tolerance",
            "po_amount": purchase_order.po_amount,
            "invoice_amount": invoice_amount,
            "difference": difference
        }

    return {
        "matched": True,
        "message": "Purchase order matched successfully",
        "purchase_order": purchase_order,
        "po_amount": purchase_order.po_amount,
        "invoice_amount": invoice_amount,
        "difference": difference
    }