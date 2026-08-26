from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.patient import Patient
from app.routers.auth import get_current_patient
from app.schemas.appointment import AppointmentOut, appointment_to_out
from app.services.booking import list_upcoming_appointments

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/{patient_ref}/appointments", response_model=list[AppointmentOut])
def list_patient_appointments(
    patient_ref: str,
    patient: Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[AppointmentOut]:
    # The token proves *who* is asking; this checks they're asking about
    # *themselves* — without it, any authenticated patient could view any
    # other patient's schedule just by changing the URL.
    if patient.patient_ref != patient_ref:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "You are not authorized to view this patient's appointments.",
        )
    appointments = list_upcoming_appointments(db, patient.id)
    return [appointment_to_out(a) for a in appointments]