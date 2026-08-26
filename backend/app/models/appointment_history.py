# from datetime import date, datetime, time

# from sqlalchemy import Date, DateTime, ForeignKey, Integer, Time
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.db.base import Base
# # from app.models.appointment import Appointment
# from typing import TYPE_CHECKING

# if TYPE_CHECKING:
#     from app.models.appointment import Appointment



# class AppointmentHistory(Base):
#     __tablename__ = "appointment_history"

#     id: Mapped[int] = mapped_column(
#         primary_key=True,
#     )

#     appointment_id: Mapped[int] = mapped_column(
#         ForeignKey("appointments.id"),
#         nullable=False,
#         index=True,
#     )

#     previous_date: Mapped[date] = mapped_column(
#         Date,
#         nullable=False,
#     )

#     previous_start_time: Mapped[time] = mapped_column(
#         Time,
#         nullable=False,
#     )

#     new_date: Mapped[date] = mapped_column(
#         Date,
#         nullable=False,
#     )

#     new_start_time: Mapped[time] = mapped_column(
#         Time,
#         nullable=False,
#     )

#     reschedule_number: Mapped[int] = mapped_column(
#         Integer,
#         nullable=False,
#     )

#     rescheduled_at: Mapped[datetime] = mapped_column(
#         DateTime,
#         default=datetime.utcnow,
#         nullable=False,
#     )

#     appointment: Mapped["Appointment"] = relationship(
#         back_populates="history",
#     )


from datetime import date, datetime, time
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezones import utc_now
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment


class AppointmentHistory(Base):
    __tablename__ = "appointment_history"

    id: Mapped[int] = mapped_column(primary_key=True)

    appointment_id: Mapped[int] = mapped_column(
        ForeignKey("appointments.id"), nullable=False, index=True
    )

    previous_date: Mapped[date] = mapped_column(Date, nullable=False)

    previous_start_time: Mapped[time] = mapped_column(Time, nullable=False)

    new_date: Mapped[date] = mapped_column(Date, nullable=False)

    new_start_time: Mapped[time] = mapped_column(Time, nullable=False)

    reschedule_number: Mapped[int] = mapped_column(Integer, nullable=False)

    rescheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    appointment: Mapped["Appointment"] = relationship(back_populates="history")