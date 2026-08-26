from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.references import generate_reference
from app.core.timezones import now_nairobi
from app.models.appointment import Appointment, AppointmentStatus
from app.models.appointment_history import AppointmentHistory
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.working_hours import WorkingHours

SLOT_MINUTES = 30
BOOKING_BUFFER = timedelta(hours=1)
MAX_RESCHEDULES = 2
_MAX_REF_COLLISION_RETRIES = 5


# --------------------------------------------------------------------------
# Availability
# --------------------------------------------------------------------------


def _generate_day_slots(start_t: time, end_t: time) -> list[time]:
    anchor = date(2000, 1, 1)  # dummy date; only time-of-day arithmetic matters
    cur = datetime.combine(anchor, start_t)
    end = datetime.combine(anchor, end_t)
    slots = []
    while cur + timedelta(minutes=SLOT_MINUTES) <= end:
        slots.append(cur.time())
        cur += timedelta(minutes=SLOT_MINUTES)
    return slots


def get_available_slots(db: Session, doctor_id: int, target_date: date) -> list[time]:
    weekday = target_date.weekday()
    working_hours = db.execute(
        select(WorkingHours).where(
            WorkingHours.doctor_id == doctor_id, WorkingHours.day_of_week == weekday
        )
    ).scalar_one_or_none()
    if working_hours is None:
        return []  # doctor doesn't work that day

    all_slots = _generate_day_slots(working_hours.start_time, working_hours.end_time)

    booked_times = set(
        db.execute(
            select(Appointment.start_time).where(
                Appointment.doctor_id == doctor_id,
                Appointment.appointment_date == target_date,
                Appointment.status == AppointmentStatus.scheduled,
            )
        ).scalars()
    )

    earliest_bookable = now_nairobi() + BOOKING_BUFFER

    available = []
    for slot_start in all_slots:
        if slot_start in booked_times:
            continue
        slot_start_dt = datetime.combine(target_date, slot_start)
        if slot_start_dt < earliest_bookable:
            continue  # can't actually be booked, so don't advertise it
        available.append(slot_start)

    return available


# --------------------------------------------------------------------------
# Shared validation pipeline (used by both booking and rescheduling)
# --------------------------------------------------------------------------


def _check_slot_alignment(t: time) -> None:
    if t.second != 0 or t.microsecond != 0 or t.minute not in (0, 30):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Appointment start time must fall on a 30-minute boundary "
            "(e.g. 09:00 or 09:30).",
        )


def _check_not_past_or_within_buffer(appointment_date: date, start_t: time) -> None:
    start_dt = datetime.combine(appointment_date, start_t)
    now = now_nairobi()
    if start_dt < now:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Cannot book or move an appointment into the past.",
        )
    if start_dt < now + BOOKING_BUFFER:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Appointments must be booked at least 1 hour in advance.",
        )


def _check_within_working_hours(
    db: Session, doctor_id: int, appointment_date: date, start_t: time, end_t: time
) -> None:
    weekday = appointment_date.weekday()
    wh = db.execute(
        select(WorkingHours).where(
            WorkingHours.doctor_id == doctor_id, WorkingHours.day_of_week == weekday
        )
    ).scalar_one_or_none()
    if wh is None or not (wh.start_time <= start_t and end_t <= wh.end_time):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Requested slot falls outside the doctor's working hours for that day.",
        )


def _check_slot_free(
    db: Session,
    doctor_id: int,
    appointment_date: date,
    start_t: time,
    exclude_appointment_id: int | None = None,
) -> None:
    query = select(Appointment.id).where(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.start_time == start_t,
        Appointment.status == AppointmentStatus.scheduled,
    )
    if exclude_appointment_id is not None:
        query = query.where(Appointment.id != exclude_appointment_id)
    if db.execute(query).first() is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "That slot is already booked. Please choose another.",
        )


def validate_and_resolve_slot(
    db: Session,
    doctor_id: int,
    appointment_date: date,
    start_t: time,
    exclude_appointment_id: int | None = None,
) -> time:
    """Runs the full validation pipeline; returns the resolved end_time."""
    _check_slot_alignment(start_t)

    end_dt = datetime.combine(appointment_date, start_t) + timedelta(
        minutes=SLOT_MINUTES
    )
    if end_dt.date() != appointment_date:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Appointment slot cannot cross midnight."
        )
    end_t = end_dt.time()

    _check_within_working_hours(db, doctor_id, appointment_date, start_t, end_t)
    _check_not_past_or_within_buffer(appointment_date, start_t)
    _check_slot_free(db, doctor_id, appointment_date, start_t, exclude_appointment_id)

    return end_t


# --------------------------------------------------------------------------
# Lookups with active/existence checks
# --------------------------------------------------------------------------


def get_active_doctor_or_error(db: Session, doctor_id: int) -> Doctor:
    doctor = db.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Doctor {doctor_id} not found")
    if not doctor.is_active:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "This doctor is not currently accepting appointments."
        )
    return doctor


def get_active_service_or_error(db: Session, service_id: int) -> Service:
    service = db.get(Service, service_id)
    if service is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Service {service_id} not found")
    if not service.is_active:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "This service is not currently offered."
        )
    return service


def get_appointment_or_404(db: Session, appointment_id: int) -> Appointment:
    appointment = db.get(Appointment, appointment_id)
    if appointment is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Appointment {appointment_id} not found"
        )
    return appointment

def get_appointment_by_ref_or_404(db: Session, booking_ref: str) -> Appointment:
    """
    Used by the cancel/reschedule endpoints, which deliberately take the
    opaque booking_ref in the URL rather than the internal integer id —
    a sequential id would be enumerable, the reference isn't.
    """
    appointment = db.execute(
        select(Appointment).where(Appointment.booking_ref == booking_ref)
    ).scalar_one_or_none()
    if appointment is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, f"Appointment {booking_ref} not found"
        )
    return appointment

def list_upcoming_appointments(db: Session, patient_id: int) -> list[Appointment]:
    """
    Shared by GET /appointments/mine and GET /patients/{patient_ref}/appointments
    — both require a verified OTP session; this is only the query, not the
    authorization check, which happens at the router level since it needs
    request-level context (the authenticated patient) this function doesn't have.
    """
    now = now_nairobi()
    return list(
        db.execute(
            select(Appointment)
            .where(
                Appointment.patient_id == patient_id,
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
        ).scalars()
    )


# --------------------------------------------------------------------------
# Booking / cancel / reschedule
# --------------------------------------------------------------------------


def create_appointment(
    db: Session,
    *,
    doctor_id: int,
    patient_id: int,
    service_id: int,
    appointment_date: date,
    start_time: time,
) -> Appointment:
    get_active_doctor_or_error(db, doctor_id)
    get_active_service_or_error(db, service_id)

    end_time = validate_and_resolve_slot(db, doctor_id, appointment_date, start_time)

    for _ in range(_MAX_REF_COLLISION_RETRIES):
        appointment = Appointment(
            booking_ref=generate_reference("CLN"),
            patient_id=patient_id,
            doctor_id=doctor_id,
            service_id=service_id,
            appointment_date=appointment_date,
            start_time=start_time,
            end_time=end_time,
            status=AppointmentStatus.scheduled,
        )
        db.add(appointment)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            # Distinguish a booking_ref collision (retry with a new one)
            # from the double-booking race (someone beat us to this exact
            # slot in the time since our pre-check) — the latter is a real
            # 409, not something to paper over with a retry.
            _check_slot_free(db, doctor_id, appointment_date, start_time)
            continue
        db.refresh(appointment)
        return appointment

    raise RuntimeError(
        "Could not generate a unique booking_ref after several attempts."
    )


def cancel_appointment(db: Session, appointment: Appointment, reason: str) -> Appointment:
    if appointment.status == AppointmentStatus.cancelled:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This appointment is already cancelled."
        )

    appointment.status = AppointmentStatus.cancelled
    appointment.cancellation_reason = reason
    db.commit()
    db.refresh(appointment)
    return appointment


def reschedule_appointment(
    db: Session, appointment: Appointment, new_date: date, new_start_time: time
) -> Appointment:
    if appointment.status == AppointmentStatus.cancelled:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Cannot reschedule an appointment that has already been cancelled.",
        )
    if appointment.reschedule_count >= MAX_RESCHEDULES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"This appointment has already been rescheduled {MAX_RESCHEDULES} times. "
            "Please cancel it and book a new appointment instead.",
        )

    new_end_time = validate_and_resolve_slot(
        db,
        appointment.doctor_id,
        new_date,
        new_start_time,
        exclude_appointment_id=appointment.id,
    )

    history_entry = AppointmentHistory(
        appointment_id=appointment.id,
        previous_date=appointment.appointment_date,
        previous_start_time=appointment.start_time,
        new_date=new_date,
        new_start_time=new_start_time,
        reschedule_number=appointment.reschedule_count + 1,
    )
    db.add(history_entry)

    appointment.appointment_date = new_date
    appointment.start_time = new_start_time
    appointment.end_time = new_end_time
    appointment.reschedule_count += 1

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "That slot is already booked. Please choose another.",
        )
    db.refresh(appointment)
    return appointment