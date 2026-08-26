import enum
from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Time,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezones import utc_now
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.appointment_history import AppointmentHistory
    from app.models.doctor import Doctor
    from app.models.patient import Patient
    from app.models.service import Service


class AppointmentStatus(str, enum.Enum):
    scheduled = "scheduled"
    cancelled = "cancelled"
    completed = "completed"
    no_show = "no_show"


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        # The actual guard against double-booking (not just the app-level
        # pre-check, which has a race window under concurrent requests).
        # Only a *scheduled* appointment counts as occupying the slot —
        # cancelled ones don't block it, so a freed slot is rebookable, and
        # completed/no_show can only ever apply to past slots anyway.
        Index(
            "uq_doctor_active_slot",
            "doctor_id",
            "appointment_date",
            "start_time",
            unique=True,
            postgresql_where=text("status = 'scheduled'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    booking_ref: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False, index=True
    )

    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)

    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False)

    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"), nullable=False)

    # Africa/Nairobi civil date/time — normalized via app.core.timezones
    # before ever reaching this model, regardless of what timezone the
    # original request was expressed in.
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False)

    start_time: Mapped[time] = mapped_column(Time, nullable=False)

    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    # Stored as a plain VARCHAR with a CHECK constraint (native_enum=False)
    # rather than a native Postgres enum type — native enums are painful to
    # alter later (ALTER TYPE ... ADD VALUE has its own transaction
    # restrictions); a CHECK constraint gives the same DB-level safety
    # without that migration friction.
    status: Mapped[AppointmentStatus] = mapped_column(
        SQLEnum(
            AppointmentStatus,
            name="ck_appointments_status",
            native_enum=False,
            length=20,
            create_constraint=True,
        ),
        nullable=False,
        default=AppointmentStatus.scheduled,
    )

    reschedule_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    
    cancellation_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    patient: Mapped["Patient"] = relationship(back_populates="appointments")

    doctor: Mapped["Doctor"] = relationship(back_populates="appointments")

    service: Mapped["Service"] = relationship(back_populates="appointments")

    history: Mapped[list["AppointmentHistory"]] = relationship(
        back_populates="appointment", cascade="all, delete-orphan"
    )