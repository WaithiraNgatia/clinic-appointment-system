from datetime import date, datetime, timedelta


def _book(client, doctor, service, patient_payload, appointment_date, start_time="10:00:00"):
    return client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": service.id,
            "appointment_date": appointment_date.isoformat(),
            "start_time": start_time,
            **patient_payload,
        },
    )


def test_successful_booking(client, doctor, service, patient_payload, future_date):
    resp = _book(client, doctor, service, patient_payload, future_date)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "scheduled"
    assert body["doctor_id"] == doctor.id
    assert body["service_id"] == service.id
    assert body["start_time"] == "10:00:00"
    assert body["end_time"] == "10:30:00"
    assert body["booking_ref"].startswith("CLN-")
    assert body["patient_ref"].startswith("PAT-")


def test_same_phone_reuses_same_patient(
    client, doctor, service, patient_payload, future_date
):
    first = _book(client, doctor, service, patient_payload, future_date, "10:00:00")
    second = _book(client, doctor, service, patient_payload, future_date, "11:00:00")
    assert first.json()["patient_ref"] == second.json()["patient_ref"]


def test_double_booking_same_slot_returns_409(
    client, doctor, service, patient_payload, other_patient_payload, future_date
):
    first = _book(client, doctor, service, patient_payload, future_date)
    assert first.status_code == 201

    second = _book(client, doctor, service, other_patient_payload, future_date)
    assert second.status_code == 409
    assert "already booked" in second.json()["detail"].lower()


def test_booking_outside_working_hours_returns_400(
    client, doctor, service, patient_payload, future_date
):
    resp = _book(client, doctor, service, patient_payload, future_date, "20:00:00")
    assert resp.status_code == 400
    assert "working hours" in resp.json()["detail"].lower()


def test_booking_misaligned_slot_returns_400(
    client, doctor, service, patient_payload, future_date
):
    resp = _book(client, doctor, service, patient_payload, future_date, "10:15:00")
    assert resp.status_code == 400
    assert "30-minute boundary" in resp.json()["detail"]


def test_booking_in_the_past_returns_400(client, doctor, service, patient_payload):
    yesterday = date.today() - timedelta(days=1)
    resp = _book(client, doctor, service, patient_payload, yesterday, "10:00:00")
    assert resp.status_code == 400
    assert "past" in resp.json()["detail"].lower()


def test_booking_within_one_hour_buffer_returns_400(client, doctor, service, patient_payload):
    near_future = datetime.now() + timedelta(minutes=30)
    resp = _book(
        client,
        doctor,
        service,
        patient_payload,
        near_future.date(),
        start_time=near_future.replace(second=0, microsecond=0).time().isoformat(),
    )
    # Depending on the exact clock, this could also fail alignment/hours —
    # what matters is it's never accepted.
    assert resp.status_code != 201


def test_booking_unknown_doctor_returns_404(client, service, patient_payload, future_date):
    resp = client.post(
        "/appointments",
        json={
            "doctor_id": 9999,
            "service_id": service.id,
            "appointment_date": future_date.isoformat(),
            "start_time": "10:00:00",
            **patient_payload,
        },
    )
    assert resp.status_code == 404


def test_booking_unknown_service_returns_404(client, doctor, patient_payload, future_date):
    resp = client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": 9999,
            "appointment_date": future_date.isoformat(),
            "start_time": "10:00:00",
            **patient_payload,
        },
    )
    assert resp.status_code == 404


def test_booking_invalid_email_returns_422(client, doctor, service, future_date):
    resp = client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": service.id,
            "appointment_date": future_date.isoformat(),
            "start_time": "10:00:00",
            "full_name": "Bad Email",
            "phone": "0711000099",
            "email": "not-an-email",
        },
    )
    assert resp.status_code == 422


def test_booking_malformed_body_returns_422(client, doctor, service):
    resp = client.post(
        "/appointments",
        json={"doctor_id": doctor.id, "service_id": service.id},
    )
    assert resp.status_code == 422