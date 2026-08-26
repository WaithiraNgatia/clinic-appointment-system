from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timezones import utc_now
from app.db.base import Base


class OtpCode(Base):
    """
    A one-time code emailed to a patient to verify they own that email
    before letting them view/cancel/reschedule appointments. The raw code
    is never stored — only a hash of it, so a database leak alone can't be
    used to authenticate as anyone.
    """

    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(primary_key=True)

    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    code_hash: Mapped[str] = mapped_column(String(128), nullable=False)

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    consumed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )