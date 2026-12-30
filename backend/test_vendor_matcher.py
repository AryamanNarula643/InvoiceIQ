from database import SessionLocal
from services.vendor_matcher import match_vendor


db = SessionLocal()

try:
    result = match_vendor(
        db,
        "ABC Technologies Pvt. Ltd."
    )

    print("Matched:", result["matched"])
    print("Active:", result["active"])
    print("Message:", result["message"])

    if result["vendor"]:
        print("Vendor ID:", result["vendor"].id)
        print("Vendor Name:", result["vendor"].vendor_name)

finally:
    db.close()