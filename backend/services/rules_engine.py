
from sqlalchemy.orm import Session

from models import Invoice
from schemas import InvoiceData

from services.vendor_matcher import match_vendor
from services.po_matcher import match_purchase_order


def evaluate_invoice(
    db: Session,
    invoice_data: InvoiceData
):

    checks = []

    # ---------------------------------
    # 1. VENDOR VALIDATION
    # ---------------------------------

    vendor_result = match_vendor(
        db,
        invoice_data.vendor_name
    )

    if not vendor_result["matched"]:
        return {
            "decision": "manual_review",
            "reason": "Vendor not found in database",
            "checks": [
                {
                    "check": "vendor_validation",
                    "status": "failed"
                }
            ]
        }

    vendor = vendor_result["vendor"]

    checks.append({
        "check": "vendor_validation",
        "status": "passed"
    })

    if not vendor_result["active"]:
        return {
            "decision": "rejected",
            "reason": "Vendor is inactive",
            "checks": checks + [{
                "check": "vendor_active",
                "status": "failed"
            }]
        }

    checks.append({
        "check": "vendor_active",
        "status": "passed"
    })

    # ---------------------------------
    # 2. DUPLICATE INVOICE DETECTION
    # ---------------------------------

    existing_invoice = db.query(Invoice).filter(
        Invoice.vendor_id == vendor.id,
        Invoice.invoice_number == invoice_data.invoice_number
    ).first()

    if existing_invoice:
        return {
            "decision": "rejected",
            "reason": "Duplicate invoice detected",
            "checks": checks + [{
                "check": "duplicate_detection",
                "status": "failed"
            }]
        }

    checks.append({
        "check": "duplicate_detection",
        "status": "passed"
    })

    # ---------------------------------
    # 3. PURCHASE ORDER VALIDATION
    # ---------------------------------

    if not invoice_data.po_number:
        return {
            "decision": "manual_review",
            "reason": "Purchase order number is missing",
            "checks": checks + [{
                "check": "purchase_order_validation",
                "status": "failed"
            }]
        }

    po_result = match_purchase_order(
        db=db,
        po_number=invoice_data.po_number,
        vendor_id=vendor.id,
        invoice_amount=invoice_data.total_amount
    )

    if not po_result["matched"]:
        return {
            "decision": "manual_review",
            "reason": po_result["message"],
            "checks": checks + [{
                "check": "purchase_order_validation",
                "status": "failed"
            }]
        }

    checks.append({
        "check": "purchase_order_validation",
        "status": "passed"
    })

    # ---------------------------------
    # 4. FINAL DECISION
    # ---------------------------------

    return {
        "decision": "approved",
        "reason": "All validation checks passed",
        "checks": checks
    }
