
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, Text,
    ForeignKey, UniqueConstraint, func
)
from sqlalchemy.orm import relationship
from database import Base


# ---------------------------------
# VENDOR TABLE
# ---------------------------------
class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    vendor_name = Column(String, nullable=False, unique=True)
    email = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    purchase_orders = relationship("PurchaseOrder", back_populates="vendor")
    invoices = relationship("Invoice", back_populates="vendor")


# ---------------------------------
# PURCHASE ORDER TABLE
# ---------------------------------
class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    po_number = Column(String, nullable=False, unique=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    po_amount = Column(Float, nullable=False)
    status = Column(String, default="pending")

    vendor = relationship("Vendor", back_populates="purchase_orders")
    invoices = relationship("Invoice", back_populates="purchase_order")


# ---------------------------------
# INVOICE TABLE
# ---------------------------------
class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)

    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=False)
    purchase_order_id = Column(
        Integer,
        ForeignKey("purchase_orders.id"),
        nullable=True
    )

    invoice_number = Column(String, nullable=False)
    invoice_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=True)

    subtotal = Column(Float, nullable=False)
    tax = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)

    currency = Column(String, default="INR")
    status = Column(String, default="pending")

    # HUMAN REVIEW FIELDS
    reviewed_at = Column(DateTime, nullable=True)
    reviewer_comment = Column(Text, nullable=True)

    # Prevent duplicate invoice numbers for the same vendor
    __table_args__ = (
        UniqueConstraint(
            "vendor_id",
            "invoice_number",
            name="unique_vendor_invoice"
        ),
    )

    vendor = relationship("Vendor", back_populates="invoices")
    purchase_order = relationship("PurchaseOrder", back_populates="invoices")


# ---------------------------------
# AUDIT LOG TABLE
# ---------------------------------
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    invoice_id = Column(
        Integer,
        ForeignKey("invoices.id"),
        nullable=True
    )

    filename = Column(String, nullable=True)
    event_type = Column(String, nullable=False)
    decision = Column(String, nullable=True)
    reason = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    invoice = relationship("Invoice")
