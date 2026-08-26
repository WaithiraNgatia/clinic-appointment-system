"""
Seeds 5 doctors (Mon-Fri, 09:00-17:00 Africa/Nairobi) and a couple of
services. Safe to re-run — it's a no-op if doctors already exist.

Usage: uv run python -m app.seed
"""

from datetime import time

from app.db.session import SessionLocal
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.working_hours import WorkingHours

DOCTORS = [
    ("Dr. Achieng Otieno", "General Practice"),
    ("Dr. Wanjiru Kamau", "Pediatrics"),
    ("Dr. Njoroge Mwangi", "Dermatology"),
    ("Dr. Amina Hassan", "Internal Medicine"),
    ("Dr. Kiptoo Rono", "General Practice"),
]

SERVICES = [
    ("General Consultation", "Standard 30-minute consultation"),
    ("Follow-up Visit", "Follow-up on a prior consultation"),
]


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(Doctor).count() > 0:
            print("Doctors already exist — skipping seed.")
            return

        for name, specialization in DOCTORS:
            doctor = Doctor(full_name=name, specialization=specialization)
            db.add(doctor)
            db.flush()
            for weekday in range(5):  # Monday-Friday
                db.add(
                    WorkingHours(
                        doctor_id=doctor.id,
                        day_of_week=weekday,
                        start_time=time(9, 0),
                        end_time=time(17, 0),
                    )
                )

        for name, description in SERVICES:
            db.add(Service(name=name, description=description))

        db.commit()
        print("Seed complete: 5 doctors (Mon-Fri, 09:00-17:00) + 2 services.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()