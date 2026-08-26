"""
Normalizes phone numbers to E.164 so the same physical number always
produces the same string, regardless of how a patient typed it
("0712345678", "254712345678", "+254 712 345 678" all become
"+254712345678"). This is what makes phone-based patient dedup actually
work — without it, the same person could accidentally create multiple
Patient rows.

Deliberately narrow for now: assumes Kenyan numbers unless a number is
already given with an explicit "+<country code>" prefix other than +254.
Good enough for a single-city clinic; would need a proper phone-parsing
library (e.g. `phonenumbers`) if the patient base becomes genuinely
international.
"""

import re

from fastapi import HTTPException, status

_KENYA_COUNTRY_CODE = "254"


class InvalidPhoneNumber(Exception):
    pass


def normalize_phone(raw: str) -> str:
    digits_and_plus = re.sub(r"[^\d+]", "", raw)

    if digits_and_plus.startswith("+"):
        candidate = digits_and_plus
    elif digits_and_plus.startswith("0"):
        # Local format, e.g. 0712345678 -> +254712345678
        candidate = f"+{_KENYA_COUNTRY_CODE}{digits_and_plus[1:]}"
    elif digits_and_plus.startswith(_KENYA_COUNTRY_CODE):
        candidate = f"+{digits_and_plus}"
    else:
        raise InvalidPhoneNumber(f"Unrecognized phone number format: {raw!r}")

    # A real phone number is realistically 8-15 digits after the '+'.
    digit_count = len(candidate) - 1
    if not (8 <= digit_count <= 15):
        raise InvalidPhoneNumber(f"Phone number has an implausible length: {raw!r}")

    return candidate


def normalize_phone_or_422(raw: str) -> str:
    """Convenience wrapper for use directly in a request-handling path."""
    try:
        return normalize_phone(raw)
    except InvalidPhoneNumber as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc