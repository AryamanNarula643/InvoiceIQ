from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional


class InvoiceData(BaseModel):
    vendor_name: str = Field(
        description="Name of the company issuing the invoice"
    )
    invoice_number: str = Field(
        description="Unique invoice identification number"
    )
    invoice_date: date = Field(
        description="Date on which the invoice was issued"
    )
    due_date: Optional[date] = None
    subtotal: float = Field(ge=0)
    tax: float = Field(ge=0)
    total_amount: float = Field(gt=0)
    currency: str = "INR"
    po_number: Optional[str] = None


class InvoiceHistoryResponse(BaseModel):
    id: int
    vendor_id: int
    purchase_order_id: Optional[int] = None
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None
    subtotal: float
    tax: float
    total_amount: float
    currency: str
    status: str
    reviewed_at: Optional[datetime] = None
    reviewer_comment: Optional[str] = None

    class Config:
        from_attributes = True


class AuditLogResponse(BaseModel):
    id: int
    invoice_id: Optional[int] = None
    filename: Optional[str] = None
    event_type: str
    decision: Optional[str] = None
    reason: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ReviewDecisionRequest(BaseModel):
    decision: str = Field(
        description="Final reviewer decision: approved or rejected"
    )
    reviewer_comment: Optional[str] = Field(
        default=None,
        description="Explanation provided by the reviewer"
    )