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


def test_otp_request_for_unregistered_email_sends_nothing(client, email_capture):
    resp = client.post("/auth/otp/request", json={"email": "nobody@example.com"})
    assert resp.status_code == 202
    assert email_capture.messages == []  # no patient with this email -> silent no-op


def test_otp_full_flow_grants_access_to_own_appointments(
    client, doctor, service, patient_payload, future_date, email_capture
):
    _book(client, doctor, service, patient_payload, future_date)

    r = client.post("/auth/otp/request", json={"email": patient_payload["email"]})
    assert r.status_code == 202
    code = email_capture.last_code()

    r = client.post(
        "/auth/otp/verify", json={"email": patient_payload["email"], "code": code}
    )
    assert r.status_code == 200
    token = r.json()["token"]
    assert token

    r = client.get("/appointments/mine", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_otp_wrong_code_rejected(client, doctor, service, patient_payload, future_date, email_capture):
    _book(client, doctor, service, patient_payload, future_date)
    client.post("/auth/otp/request", json={"email": patient_payload["email"]})
    email_capture.last_code()  # consume/validate a real code was sent

    resp = client.post(
        "/auth/otp/verify", json={"email": patient_payload["email"], "code": "000000"}
    )
    assert resp.status_code == 401


def test_otp_cannot_be_reused_after_verification(
    client, doctor, service, patient_payload, future_date, email_capture
):
    _book(client, doctor, service, patient_payload, future_date)
    client.post("/auth/otp/request", json={"email": patient_payload["email"]})
    code = email_capture.last_code()

    first = client.post(
        "/auth/otp/verify", json={"email": patient_payload["email"], "code": code}
    )
    assert first.status_code == 200

    second = client.post(
        "/auth/otp/verify", json={"email": patient_payload["email"], "code": code}
    )
    assert second.status_code == 401


def test_mine_requires_auth_header(client):
    resp = client.get("/appointments/mine")
    assert resp.status_code == 401


def test_mine_rejects_garbage_token(client):
    resp = client.get(
        "/appointments/mine", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert resp.status_code == 401