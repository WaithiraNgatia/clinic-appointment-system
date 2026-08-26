import hashlib
import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timezones import utc_now
from app.models.auth_session import AuthSession
from app.models.otp_code import OtpCode
from app.models.patient import Patient
from app.services import email as email_service

OTP_LENGTH = 6
OTP_EXPIRY = timedelta(minutes=10)
SESSION_EXPIRY = timedelta(hours=24)
MAX_OTP_ATTEMPTS = 5

# Note on hashing: sha256 alone is weak against brute force for a
# low-entropy 6-digit code if the DB ever leaked — the real protection
# here is the 10-minute expiry, the 5-attempt cap below, and one-time
# consumption, not the hash strength itself. Acceptable for this scope;
# worth revisiting (e.g. a slow hash, or a longer code) if this ever
# handles real patient data at scale.
def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def request_otp(db: Session, email: str) -> None:
    """
    Always completes without raising, whether or not a patient with this
    email exists — deliberately avoids letting the endpoint be used to
    check which emails are registered.
    """
    patient = db.execute(
        select(Patient).where(Patient.email == email)
    ).scalar_one_or_none()
    if patient is None:
        return

    code = "".join(secrets.choice("0123456789") for _ in range(OTP_LENGTH))
    otp = OtpCode(
        email=email,
        code_hash=_hash_code(code),
        expires_at=utc_now() + OTP_EXPIRY,
    )
    db.add(otp)
    db.commit()

    email_service.default_email_sender.send(
        to=email,
        subject="Your verification code",
        body=f"Your verification code is {code}. It expires in 10 minutes.",
    )


def verify_otp(db: Session, email: str, code: str) -> AuthSession:
    """Returns a new AuthSession on success; raises 401 otherwise."""
    otp = db.execute(
        select(OtpCode)
        .where(OtpCode.email == email, OtpCode.consumed.is_(False))
        .order_by(OtpCode.created_at.desc())
    ).scalars().first()

    if otp is None or otp.expires_at < utc_now():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired code.")

    if otp.attempt_count >= MAX_OTP_ATTEMPTS:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Too many attempts. Request a new code."
        )

    if _hash_code(code) != otp.code_hash:
        otp.attempt_count += 1
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired code.")

    otp.consumed = True

    patient = db.execute(
        select(Patient).where(Patient.email == email)
    ).scalar_one_or_none()
    if patient is None:
        # Shouldn't happen — request_otp only ever sends a code for an
        # existing patient — but guard against it rather than assume.
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired code.")

    session = AuthSession(
        token=secrets.token_urlsafe(32),
        patient_id=patient.id,
        expires_at=utc_now() + SESSION_EXPIRY,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_patient_from_token(db: Session, token: str) -> Patient:
    session = db.execute(
        select(AuthSession).where(AuthSession.token == token)
    ).scalar_one_or_none()
    if session is None or session.expires_at < utc_now():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session.")
    return session.patient