"""
Generates short, opaque, human-readable reference codes (e.g. "PAT-9K2M7X",
"CLN-7F4K92"). Used for both Patient.patient_ref and Appointment.booking_ref
— same shape, same collision-handling needs, so one implementation covers
both rather than duplicating this logic in two service modules.
"""

import secrets

# Excludes visually ambiguous characters (0/O, 1/I/L) since these codes are
# meant to be read aloud or typed back in by a patient.
_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def generate_reference(prefix: str, length: int = 6) -> str:
    suffix = "".join(secrets.choice(_ALPHABET) for _ in range(length))
    return f"{prefix}-{suffix}"