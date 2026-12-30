import os
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.core import engine, hash_password
from backend.models import User, PatientProfile, DoctorProfile

if os.getenv("DEMO_SEED_ENABLED") != "true" or os.getenv("APP_ENV") != "development":
    raise SystemExit("Demo seed is disabled")

people = [("Riya", "riya", "patient"), ("Aman", "aman", "patient"),
          ("Priya", "priya", "patient"), ("Dr. Arjun Rao", "arjun", "doctor")]

with Session(engine) as db:
    for name, handle, role in people:
        email = f"{handle}@medmemory.in"
        if db.scalar(select(User).where(User.email == email)):
            continue
        user = User(name=name, email=email, role=role,
                    password_hash=hash_password("demo123"))
        db.add(user)
        db.flush()
        db.add(DoctorProfile(user_id=user.id, specialty="Orthopaedics")
               if role == "doctor" else PatientProfile(user_id=user.id))
    db.commit()
