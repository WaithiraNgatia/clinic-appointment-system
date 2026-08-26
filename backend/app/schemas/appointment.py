from datetime import date as date_
from datetime import datetime, time

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.appointment import Appointment, AppointmentStatus


class AppointmentCreate(BaseModel):
    doctor_id: int
    service_id: int
    appointment_date: date_ = Field(description="Local date (Africa/Nairobi)")
    start_time: time = Field(description="Local start time (Africa/Nairobi), e.g. 09:30")

    # Patient details, inline — no account/login required. The same phone
    # number always resolves to the same underlying patient record.
    full_name: str = Field(min_length=1, max_length=150)
    phone: str = Field(description="Any reasonable format; normalized server-side")
    email: EmailStr


class AppointmentReschedule(BaseModel):
    appointment_date: date_
    start_time: time


class AppointmentCancel(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class AppointmentOut(BaseModel):
    booking_ref: str
    doctor_id: int
    service_id: int
    patient_ref: str
    appointment_date: date_
    start_time: time
    end_time: time
    status: AppointmentStatus
    reschedule_count: int
    cancellation_reason: str | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


def appointment_to_out(appointment: Appointment) -> AppointmentOut:
    """
    Explicit conversion rather than AppointmentOut.model_validate(appointment)
    directly, because `patient_ref` is reached through the `patient`
    relationship, not a direct column — `from_attributes` alone won't
    traverse that.
    """
    return AppointmentOut(
        booking_ref=appointment.booking_ref,
        doctor_id=appointment.doctor_id,
        service_id=appointment.service_id,
        patient_ref=appointment.patient.patient_ref,
        appointment_date=appointment.appointment_date,
        start_time=appointment.start_time,
        end_time=appointment.end_time,
        status=appointment.status,
        reschedule_count=appointment.reschedule_count,
        cancellation_reason=appointment.cancellation_reason,
        created_at=appointment.created_at,
    )