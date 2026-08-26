from fastapi import APIRouter, Depends, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.core.timezones import now_nairobi
from app.models.appointment import Appointment, AppointmentStatus
from app.models.patient import Patient
from app.routers.auth import get_current_patient
from app.schemas.appointment import (
    AppointmentCancel,
    AppointmentCreate,
    AppointmentOut,
    AppointmentReschedule,
    appointment_to_out,
)
from app.services.booking import (
    cancel_appointment,
    create_appointment,
    get_appointment_by_ref_or_404,
    reschedule_appointment,
)
from app.services.patients import get_or_create_patient

router = APIRouter(prefix="/appointments", tags=["appointments"])

@router.get("/mine", response_model=list[AppointmentOut])
def list_my_appointments(
    patient: Patient = Depends(get_current_patient),
    db: Session = Depends(get_db),
) -> list[AppointmentOut]:
    now = now_nairobi()
    appointments = db.execute(
        select(Appointment)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status == AppointmentStatus.scheduled,
            or_(
                Appointment.appointment_date > now.date(),
                and_(
                    Appointment.appointment_date == now.date(),
                    Appointment.start_time >= now.time(),
                ),
            ),
        )
        .order_by(Appointment.appointment_date, Appointment.start_time)
    ).scalars().all()
    return [appointment_to_out(a) for a in appointments]

@router.get("/{booking_ref}", response_model=AppointmentOut)
def get_appointment(booking_ref: str, db: Session = Depends(get_db)) -> AppointmentOut:
    appointment = get_appointment_by_ref_or_404(db, booking_ref)
    return appointment_to_out(appointment)



@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreate, db: Session = Depends(get_db)
) -> AppointmentOut:
    patient = get_or_create_patient(
        db, full_name=payload.full_name, phone=payload.phone, email=payload.email
    )
    appointment = create_appointment(
        db,
        doctor_id=payload.doctor_id,
        patient_id=patient.id,
        service_id=payload.service_id,
        appointment_date=payload.appointment_date,
        start_time=payload.start_time,
    )
    return appointment_to_out(appointment)


@router.patch("/{booking_ref}/cancel", response_model=AppointmentOut)
def cancel(
    booking_ref: str, payload: AppointmentCancel, db: Session = Depends(get_db)
) -> AppointmentOut:
    appointment = get_appointment_by_ref_or_404(db, booking_ref)
    appointment = cancel_appointment(db, appointment, reason=payload.reason)
    return appointment_to_out(appointment)


@router.patch("/{booking_ref}/reschedule", response_model=AppointmentOut)
def reschedule(
    booking_ref: str, payload: AppointmentReschedule, db: Session = Depends(get_db)
) -> AppointmentOut:
    appointment = get_appointment_by_ref_or_404(db, booking_ref)
    appointment = reschedule_appointment(
        db, appointment, payload.appointment_date, payload.start_time
    )
    return appointment_to_out(appointment)