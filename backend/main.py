
import os
import requests
import traceback

from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import ValidationError

from database import get_db, engine, Base
from seed_demo_data import seed_demo_data
from models import Invoice, AuditLog
from schemas import (
    InvoiceHistoryResponse,
    AuditLogResponse,
    ReviewDecisionRequest
)
from workflows.invoice_workflow import process_invoice


app = FastAPI(
    title="InvoiceIQ",
    description="AI-powered Accounts Payable Automation",
    version="1.0.0"
)


# ---------------------------------
# CORS CONFIGURATION
# ---------------------------------

# Read allowed frontend URLs from environment variables.
# Localhost remains available for local development.

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173"
)

allowed_origins = [
    origin.strip()
    for origin in frontend_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------
# DATABASE INITIALIZATION
# ---------------------------------

@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)
    seed_demo_data()


@app.get("/")
def home():
    return {
        "message": "Welcome to InvoiceIQ",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# ---------------------------------
# UPLOAD AND PROCESS INVOICE
# ---------------------------------

@app.post("/invoices/upload")
async def upload_invoice(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    try:
        result = process_invoice(contents, db, file.filename)

    except requests.RequestException as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=503,
            detail=f"AI service communication error: {str(error)}"
        )

    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail=f"Invoice data validation failed: {str(error)}"
        )

    except Exception as error:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Invoice processing failed: {str(error)}"
        )

    return {
        "filename": file.filename,
        **result
    }


# ---------------------------------
# GET ALL INVOICES
# ---------------------------------

@app.get(
    "/invoices",
    response_model=List[InvoiceHistoryResponse]
)
def get_all_invoices(
    status: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(Invoice)

    if status:
        query = query.filter(
            func.lower(Invoice.status) == status.strip().lower()
        )

    return (
        query
        .order_by(Invoice.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# ---------------------------------
# GET INVOICES REQUIRING MANUAL REVIEW
# ---------------------------------

@app.get(
    "/invoices/review",
    response_model=List[InvoiceHistoryResponse]
)
def get_pending_reviews(db: Session = Depends(get_db)):
    return (
        db.query(Invoice)
        .filter(Invoice.status == "manual_review")
        .order_by(Invoice.id.desc())
        .all()
    )


# ---------------------------------
# REVIEW AND APPROVE / REJECT INVOICE
# ---------------------------------

@app.patch(
    "/invoices/{invoice_id}/review",
    response_model=InvoiceHistoryResponse
)
def review_invoice(
    invoice_id: int,
    review: ReviewDecisionRequest,
    db: Session = Depends(get_db)
):
    decision = review.decision.strip().lower()

    if decision not in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Decision must be either 'approved' or 'rejected'"
        )

    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    if invoice.status != "manual_review":
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invoice cannot be reviewed because its current "
                f"status is '{invoice.status}'"
            )
        )

    try:
        invoice.status = decision
        invoice.reviewed_at = datetime.utcnow()
        invoice.reviewer_comment = review.reviewer_comment

        audit_log = AuditLog(
            invoice_id=invoice.id,
            event_type="MANUAL_REVIEW_COMPLETED",
            decision=decision,
            reason=(
                review.reviewer_comment
                or "No reviewer comment provided"
            )
        )

        db.add(audit_log)
        db.commit()
        db.refresh(invoice)

    except Exception:
        db.rollback()
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Failed to save the review decision"
        )

    return invoice


# ---------------------------------
# GET ALL AUDIT LOGS
# ---------------------------------

@app.get(
    "/audit-logs",
    response_model=List[AuditLogResponse]
)
def get_all_audit_logs(
    invoice_id: Optional[int] = Query(default=None, ge=1),
    decision: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog)

    if invoice_id is not None:
        query = query.filter(
            AuditLog.invoice_id == invoice_id
        )

    if decision:
        query = query.filter(
            func.lower(AuditLog.decision) == decision.strip().lower()
        )

    return (
        query
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# ---------------------------------
# DELETE A SINGLE INVOICE
# ---------------------------------

@app.delete("/invoices/{invoice_id}")
def delete_invoice(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()

    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")

    try:
        # Remove dependent audit records before deleting the invoice.
        db.query(AuditLog).filter(AuditLog.invoice_id == invoice_id).delete(
            synchronize_session=False
        )
        db.delete(invoice)
        db.commit()
    except Exception:
        db.rollback()
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Failed to delete invoice")

    return {"message": f"Invoice {invoice_id} and its audit history were deleted."}


# ---------------------------------
# RESET ALL INVOICES FOR A FRESH DEMO
# ---------------------------------

@app.delete("/invoices")
def reset_all_invoices(db: Session = Depends(get_db)):
    try:
        # Clear all audit events, including rejected attempts without an invoice row,
        # so the next demo starts with a clean invoice and audit history.
        db.query(AuditLog).delete(synchronize_session=False)
        deleted_count = db.query(Invoice).delete(synchronize_session=False)
        db.commit()
    except Exception:
        db.rollback()
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Failed to reset invoice data")

    return {
        "message": "Invoice records and audit history were cleared.",
        "deleted_invoices": deleted_count
    }


# ---------------------------------
# GET INVOICE BY ID
# ---------------------------------

@app.get(
    "/invoices/{invoice_id}",
    response_model=InvoiceHistoryResponse
)
def get_invoice_by_id(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    return invoice


# ---------------------------------
# GET AUDIT HISTORY FOR AN INVOICE
# ---------------------------------

@app.get(
    "/invoices/{invoice_id}/audit",
    response_model=List[AuditLogResponse]
)
def get_invoice_audit_history(
    invoice_id: int,
    db: Session = Depends(get_db)
):
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found"
        )

    return (
        db.query(AuditLog)
        .filter(AuditLog.invoice_id == invoice_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .all()
    )
