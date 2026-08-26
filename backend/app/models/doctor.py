# from datetime import datetime

# from sqlalchemy import DateTime, String
# from sqlalchemy.orm import Mapped, mapped_column, relationship

# from app.db.base import Base
# # from app.models.appointment import Appointment
# from typing import TYPE_CHECKING

# if TYPE_CHECKING:
#     from app.models.appointment import Appointment


# class Doctor(Base):
#     __tablename__ = "doctors"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     full_name: Mapped[str] = mapped_column(
#         String(150),
#         nullable=False,
#     )

#     specialization: Mapped[str | None] = mapped_column(
#         String(150),
#         nullable=True,
#     )

#     is_active: Mapped[bool] = mapped_column(
#         default=True,
#         nullable=False,
#     )

#     created_at: Mapped[datetime] = mapped_column(
#         DateTime,
#         default=datetime.utcnow,
#         nullable=False,
#     )

#     appointments: Mapped[list["Appointment"]] = relationship(
#         back_populates="doctor",
#     )

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezones import utc_now
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.appointment import Appointment
    from app.models.working_hours import WorkingHours


class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(primary_key=True)

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)

    specialization: Mapped[str | None] = mapped_column(String(150), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    appointments: Mapped[list["Appointment"]] = relationship(back_populates="doctor")

    working_hours: Mapped[list["WorkingHours"]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )