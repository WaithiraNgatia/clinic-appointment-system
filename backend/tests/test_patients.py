def _book(client, doctor, service, patient_payload, future_date, start_time="10:00:00"):
    return client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": service.id,
            "appointment_date": future_date.isoformat(),
            "start_time": start_time,
            **patient_payload,
        },
    ).json()


def _get_token(client, email, email_capture):
    client.post("/auth/otp/request", json={"email": email})
    code = email_capture.last_code()
    r = client.post("/auth/otp/verify", json={"email": email, "code": code})
    return r.json()["token"]


def test_patient_can_view_own_appointments(
    client, doctor, service, patient_payload, future_date, email_capture
):
    appt = _book(client, doctor, service, patient_payload, future_date)
    token = _get_token(client, patient_payload["email"], email_capture)

    resp = client.get(
        f"/patients/{appt['patient_ref']}/appointments",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()[0]["booking_ref"] == appt["booking_ref"]


def test_patient_cannot_view_another_patients_appointments(
    client, doctor, service, patient_payload, other_patient_payload, future_date, email_capture
):
    _book(client, doctor, service, patient_payload, future_date, "10:00:00")
    other_appt = _book(client, doctor, service, other_patient_payload, future_date, "11:00:00")

    # A valid token for patient A, used to try to view patient B's list.
    my_token = _get_token(client, patient_payload["email"], email_capture)

    resp = client.get(
        f"/patients/{other_appt['patient_ref']}/appointments",
        headers={"Authorization": f"Bearer {my_token}"},
    )
    assert resp.status_code == 403


def test_patient_appointments_requires_auth(client, doctor, service, patient_payload, future_date):
    appt = _book(client, doctor, service, patient_payload, future_date)
    resp = client.get(f"/patients/{appt['patient_ref']}/appointments")
    assert resp.status_code == 401