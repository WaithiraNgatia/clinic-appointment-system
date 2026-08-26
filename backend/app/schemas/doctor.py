from datetime import date as date_
from datetime import time

from pydantic import BaseModel, ConfigDict, Field


class DoctorOut(BaseModel):
    id: int
    full_name: str
    specialization: str | None = None

    model_config = ConfigDict(from_attributes=True)


class AvailabilityResponse(BaseModel):
    doctor_id: int
    date: date_
    slot_minutes: int = 30
    available_slots: list[time] = Field(
        description="Local (Africa/Nairobi) start times of free 30-minute slots"
    )