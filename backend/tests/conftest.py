import os
from datetime import date, time, timedelta
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env.test", override=True)

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://clinic:clinic@localhost:5432/clinic_booking_test",
)

import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import SessionLocal, engine, get_db
from app.main import app
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.working_hours import WorkingHours


@pytest.fixture(autouse=True)
def _reset_schema():
    """Fresh schema for every test — keeps the unique-slot constraint honest."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def _override_get_db():
        try:
            yield db
        finally:
            pass

    # app.dependency_overrides[get_db] = _override_get_db
    # with TestClient(app) as c:
    #     yield c
    # app.dependency_overrides.clear()
    
    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def doctor(db):
    d = Doctor(full_name="Dr. Test Subject", specialization="General Practice")
    db.add(d)
    db.flush()
    # Working every day, wide hours, so test dates don't need to chase weekdays.
    for weekday in range(7):
        db.add(
            WorkingHours(
                doctor_id=d.id,
                day_of_week=weekday,
                start_time=time(8, 0),
                end_time=time(18, 0),
            )
        )
    db.commit()
    db.refresh(d)
    return d


@pytest.fixture
def service(db):
    s = Service(name="Test Consultation", description="A test service")
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@pytest.fixture
def future_date() -> date:
    """A date comfortably in the future relative to 'now', any test-run day."""
    return date.today() + timedelta(days=3)


@pytest.fixture
def patient_payload():
    return {
        "full_name": "Jane Doe",
        "phone": "0711000001",
        "email": "jane@example.com",
    }


@pytest.fixture
def other_patient_payload():
    return {
        "full_name": "John Roe",
        "phone": "0711000002",
        "email": "john@example.com",
    }


@pytest.fixture
def email_capture(monkeypatch):
    """
    Replaces the real email sender with one that captures what would have
    been sent, so OTP tests can extract the actual code without needing a
    real email provider.
    """
    import re

    from app.services import email as email_service

    sent = []

    class CapturingSender:
        def send(self, *, to, subject, body):
            sent.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr(email_service, "default_email_sender", CapturingSender())

    class Capture:
        def last_code(self) -> str:
            assert sent, "No email was sent"
            match = re.search(r"code is (\d{6})", sent[-1]["body"])
            assert match, f"Could not find a 6-digit code in: {sent[-1]['body']}"
            return match.group(1)

        @property
        def messages(self):
            return sent

    return Capture()