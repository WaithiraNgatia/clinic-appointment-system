from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.phone import normalize_phone_or_422
from app.core.references import generate_reference
from app.models.patient import Patient

_MAX_REF_COLLISION_RETRIES = 5


def get_or_create_patient(
    db: Session, *, full_name: str, phone: str, email: str
) -> Patient:
    """
    The core of the guest-booking model: the same phone number always
    resolves to the same Patient row, with no login required. If this is
    a new number, a Patient is created with a freshly generated
    patient_ref (retried on the astronomically rare chance of a collision,
    since it's the DB's unique constraint — not this code — that's the
    actual source of truth on uniqueness).
    """
    normalized_phone = normalize_phone_or_422(phone)

    existing = db.execute(
        select(Patient).where(Patient.phone == normalized_phone)
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    for _ in range(_MAX_REF_COLLISION_RETRIES):
        patient = Patient(
            patient_ref=generate_reference("PAT"),
            full_name=full_name,
            phone=normalized_phone,
            email=email,
        )
        db.add(patient)
        try:
            db.flush()  # surfaces IntegrityError without committing yet
        except IntegrityError:
            db.rollback()
            # Could be a (vanishingly rare) patient_ref collision, or a
            # genuine race: someone else just created this exact phone
            # number a moment ago. Distinguish by re-checking — if it's
            # the latter, use their row rather than blindly retrying.
            existing = db.execute(
                select(Patient).where(Patient.phone == normalized_phone)
            ).scalar_one_or_none()
            if existing is not None:
                return existing
            continue
        return patient

    raise RuntimeError(
        "Could not generate a unique patient_ref after several attempts — "
        "this should be virtually impossible; check the reference generator."
    )