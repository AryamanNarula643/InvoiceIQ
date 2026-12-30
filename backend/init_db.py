from database import engine, Base
import models

# Create all database tables
Base.metadata.create_all(bind=engine)

print("Database initialised successfully!")

# Display the tables created
print("Tables created:", list(Base.metadata.tables.keys()))