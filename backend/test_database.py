from database import SessionLocal
from models import Vendor

# Create a database session
db = SessionLocal()

try:
    # Check whether the vendor already exists
    vendor = db.query(Vendor).filter(
        Vendor.vendor_name == "ABC Technologies Pvt. Ltd."
    ).first()

    # Insert the vendor if it does not exist
    if vendor is None:
        vendor = Vendor(
            vendor_name="ABC Technologies Pvt. Ltd.",
            email="accounts@abc-tech.example",
            is_active=True
        )

        db.add(vendor)
        db.commit()
        db.refresh(vendor)

        print("Vendor inserted successfully!")

    else:
        print("Vendor already exists!")

    # Retrieve the vendor
    saved_vendor = db.query(Vendor).filter(
        Vendor.vendor_name == "ABC Technologies Pvt. Ltd."
    ).first()

    print("\nRetrieved vendor:")
    print("ID:", saved_vendor.id)
    print("Name:", saved_vendor.vendor_name)
    print("Email:", saved_vendor.email)
    print("Active:", saved_vendor.is_active)

finally:
    db.close()