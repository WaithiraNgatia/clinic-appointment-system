from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezones import utc_now
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.patient import Patient


class AuthSession(Base):
    """
    Issued after a patient successfully verifies an OTP. The opaque token
    (generated with Python's `secrets` module, not a JWT — we don't need
    signed claims, just an unguessable key backed by a DB lookup) is what
    every "manage my appointments" endpoint requires.
    """

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)

    token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    patient: Mapped["Patient"] = relationship()