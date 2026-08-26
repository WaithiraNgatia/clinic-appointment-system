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