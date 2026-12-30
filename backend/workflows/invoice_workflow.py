
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from models import Invoice, Vendor, PurchaseOrder, AuditLog

from services.pdf_extractor import extract_text_from_pdf
from services.ocr_service import extract_text_using_ocr
from services.llm_extractor import extract_invoice_data
from services.rules_engine import evaluate_invoice


# ---------------------------------
# NORMALISE INVOICE DECISIONS
# ---------------------------------
def normalize_decision(decision: str) -> str:

    decision = decision.strip().lower()

    decision_mapping = {
        "approve": "approved",
        "approved": "approved",

        "manual_review": "manual_review",

        "reject": "rejected",
        "rejected": "rejected"
    }

    if decision not in decision_mapping:
        raise ValueError(
            f"Unsupported invoice decision: {decision}"
        )

    return decision_mapping[decision]


# ---------------------------------
# WRITE AUDIT LOG
# ---------------------------------
def write_audit_log(
    db: Session,
    event_type: str,
    filename: str = None,
    invoice_id: int = None,
    decision: str = None,
    reason: str = None
):

    audit_entry = AuditLog(
        invoice_id=invoice_id,
        filename=filename,
        event_type=event_type,
        decision=decision,
        reason=reason
    )

    db.add(audit_entry)
    db.commit()


# ---------------------------------
# PROCESS INVOICE
# ---------------------------------
def process_invoice(
    contents: bytes,
    db: Session,
    filename: str = None
):

    # Step 1: Extract embedded PDF text
    extracted_text, page_count = extract_text_from_pdf(contents)

    extraction_method = "pdf_text_extraction"

    # Step 2: Use OCR if embedded text is unavailable
    if not extracted_text.strip():
        extracted_text, page_count = extract_text_using_ocr(contents)
        extraction_method = "tesseract_ocr"

    # Step 3: Stop if no readable text is available
    if not extracted_text.strip():

        reason = "Unable to extract readable text from the PDF."

        write_audit_log(
            db=db,
            event_type="EXTRACTION_FAILED",
            filename=filename,
            reason=reason
        )

        return {
            "status": "extraction_failed",
            "message": reason,
            "page_count": page_count,
            "extraction_method": extraction_method
        }

    # Step 4: Extract structured invoice data using Qwen
    invoice_data = extract_invoice_data(extracted_text)

    # Step 5: Evaluate using deterministic business rules
    decision_result = evaluate_invoice(db, invoice_data)

    decision = normalize_decision(decision_result["decision"])
    reason = decision_result["reason"]

    # Step 6: Handle duplicate invoices
    if reason == "Duplicate invoice detected":

        write_audit_log(
            db=db,
            event_type="INVOICE_PROCESSED",
            filename=filename,
            decision=decision,
            reason=reason
        )

        return {
            "status": "processed",
            "page_count": page_count,
            "extraction_method": extraction_method,
            "invoice_data": invoice_data.model_dump(mode="json"),
            "decision": decision,
            "reason": reason,
            "checks": decision_result["checks"],
            "database_saved": False
        }

    # Step 7: Find vendor. If it is unknown, create an inactive placeholder
    # so the invoice can still be persisted and routed to human review.
    vendor = db.query(Vendor).filter(
        Vendor.vendor_name.ilike(invoice_data.vendor_name.strip())
    ).first()

    unknown_vendor_created = False

    if vendor is None:
        vendor = Vendor(
            vendor_name=invoice_data.vendor_name.strip(),
            email=None,
            is_active=False
        )
        db.add(vendor)
        db.flush()
        unknown_vendor_created = True

    # Step 8: Find associated purchase order
    purchase_order = None

    if invoice_data.po_number:
        purchase_order = db.query(PurchaseOrder).filter(
            PurchaseOrder.po_number == invoice_data.po_number.strip(),
            PurchaseOrder.vendor_id == vendor.id
        ).first()

    # Step 9: Create invoice record with canonical status
    invoice = Invoice(
        vendor_id=vendor.id,
        purchase_order_id=(
            purchase_order.id if purchase_order else None
        ),
        invoice_number=invoice_data.invoice_number,
        invoice_date=invoice_data.invoice_date,
        due_date=invoice_data.due_date,
        subtotal=invoice_data.subtotal,
        tax=invoice_data.tax,
        total_amount=invoice_data.total_amount,
        currency=invoice_data.currency,
        status=decision
    )

    # Step 10: Save invoice
    try:
        db.add(invoice)
        db.commit()
        db.refresh(invoice)

    except IntegrityError:
        db.rollback()

        reason = "Duplicate invoice detected during database insertion"

        write_audit_log(
            db=db,
            event_type="INVOICE_PROCESSED",
            filename=filename,
            decision="rejected",
            reason=reason
        )

        return {
            "status": "processed",
            "page_count": page_count,
            "extraction_method": extraction_method,
            "invoice_data": invoice_data.model_dump(mode="json"),
            "decision": "rejected",
            "reason": reason,
            "checks": decision_result["checks"],
            "database_saved": False
        }

    # Step 11: Record processing outcome
    write_audit_log(
        db=db,
        event_type="INVOICE_PROCESSED",
        filename=filename,
        invoice_id=invoice.id,
        decision=decision,
        reason=reason
    )

    # Step 12: Return processing result
    return {
        "status": "processed",
        "page_count": page_count,
        "extraction_method": extraction_method,
        "invoice_id": invoice.id,
        "invoice_data": invoice_data.model_dump(mode="json"),
        "decision": decision,
        "reason": reason,
        "checks": decision_result["checks"],
        "database_saved": True
    }
