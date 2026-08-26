# from datetime import datetime

# from sqlalchemy import DateTime, String
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.db.base import Base
# # from app.models.appointment import Appointment
# from typing import TYPE_CHECKING

# if TYPE_CHECKING:
#     from app.models.appointment import Appointment

# class Patient(Base):
#     __tablename__ = "patients"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     full_name: Mapped[str] = mapped_column(
#         String(150),
#         nullable=False,
#     )

#     phone: Mapped[str] = mapped_column(
#         String(20),
#         nullable=False,
#         unique=True,
#     )

#     email: Mapped[str | None] = mapped_column(
#         String(255),
#         nullable=True,
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime,
#         default=datetime.utcnow,
#         nullable=False,
#     )

#     appointments: Mapped[list["Appointment"]] = relationship(
#         back_populates="patient",
#     )
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezones import utc_now
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Public opaque identifier (e.g. "PAT-9K2M7X"), shown to the patient and
    # used for "all my appointments" lookups. Never expose `id` directly —
    # it's a sequential integer and therefore enumerable.
    patient_ref: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False, index=True
    )

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)

    # Unique + normalized (E.164) at the service layer — this is the
    # natural dedup key: the same phone number always resolves to the same
    # Patient row across bookings, with no account/login required.
    phone: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)

    # Required (not nullable) — doubles as the OTP verification channel for
    # managing existing appointments.
    email: Mapped[str] = mapped_column(String(255), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="patient")