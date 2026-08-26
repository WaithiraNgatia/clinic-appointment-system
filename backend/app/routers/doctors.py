from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.doctor import Doctor
from app.schemas.doctor import AvailabilityResponse, DoctorOut
from app.services.booking import get_active_doctor_or_error, get_available_slots

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.get("", response_model=list[DoctorOut])
def list_doctors(db: Session = Depends(get_db)) -> list[DoctorOut]:
    doctors = db.execute(
        select(Doctor).where(Doctor.is_active.is_(True)).order_by(Doctor.full_name)
    ).scalars().all()
    return list(doctors)


@router.get("/{doctor_id}/availability", response_model=AvailabilityResponse)
def get_doctor_availability(
    doctor_id: int, date: date, db: Session = Depends(get_db)
) -> AvailabilityResponse:
    get_active_doctor_or_error(db, doctor_id)
    slots = get_available_slots(db, doctor_id, date)
    return AvailabilityResponse(doctor_id=doctor_id, date=date, available_slots=slots)