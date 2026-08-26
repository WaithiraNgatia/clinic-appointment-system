"""
Proves the double-booking guard holds under real concurrency. Two threads
race to book the exact same slot; the DB's partial unique index must
ensure exactly one wins. Deliberately does NOT override get_db, so each
thread's request goes through the real dependency (a fresh Session per
request against the same test database) — that's the only way to
genuinely exercise the DB-level constraint rather than an in-memory
Python race that a shared-session test double would hide.
"""

import threading

from fastapi.testclient import TestClient

from app.main import app


def test_concurrent_bookings_for_same_slot_only_one_succeeds(
    doctor, service, patient_payload, other_patient_payload, future_date
):
    assert app.dependency_overrides == {}

    results = []

    def book(payload):
        client = TestClient(app)
        resp = client.post(
            "/appointments",
            json={
                "doctor_id": doctor.id,
                "service_id": service.id,
                "appointment_date": future_date.isoformat(),
                "start_time": "12:00:00",
                **payload,
            },
        )
        results.append(resp.status_code)

    t1 = threading.Thread(target=book, args=(patient_payload,))
    t2 = threading.Thread(target=book, args=(other_patient_payload,))
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    assert sorted(results) == [201, 409]