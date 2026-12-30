from sqlalchemy.orm import Session

from models import Vendor


def match_vendor(db: Session, extracted_vendor_name: str):

    # Search for the vendor without considering letter case
    vendor = db.query(Vendor).filter(
        Vendor.vendor_name.ilike(extracted_vendor_name.strip())
    ).first()

    # Vendor does not exist
    if vendor is None:
        return {
            "matched": False,
            "active": False,
            "vendor": None,
            "message": "Vendor not found in database"
        }

    # Vendor exists but is inactive
    if not vendor.is_active:
        return {
            "matched": True,
            "active": False,
            "vendor": vendor,
            "message": "Vendor exists but is inactive"
        }

    # Vendor exists and is active
    return {
        "matched": True,
        "active": True,
        "vendor": vendor,
        "message": "Vendor matched successfully"
    }