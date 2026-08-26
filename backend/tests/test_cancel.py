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


def test_cancel_appointment_succeeds(client, doctor, service, patient_payload, future_date):
    appt = _book(client, doctor, service, patient_payload, future_date)
    resp = client.patch(
        f"/appointments/{appt['booking_ref']}/cancel",
        json={"reason": "Patient feeling better"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "cancelled"
    assert body["cancellation_reason"] == "Patient feeling better"


def test_cancel_already_cancelled_returns_409(
    client, doctor, service, patient_payload, future_date
):
    appt = _book(client, doctor, service, patient_payload, future_date)
    client.patch(
        f"/appointments/{appt['booking_ref']}/cancel", json={"reason": "first cancel"}
    )
    resp = client.patch(
        f"/appointments/{appt['booking_ref']}/cancel", json={"reason": "again"}
    )
    assert resp.status_code == 409
    assert "already cancelled" in resp.json()["detail"].lower()


def test_cancel_unknown_booking_ref_returns_404(client):
    resp = client.patch("/appointments/CLN-NOPE99/cancel", json={"reason": "n/a"})
    assert resp.status_code == 404


def test_cancel_requires_a_reason(client, doctor, service, patient_payload, future_date):
    appt = _book(client, doctor, service, patient_payload, future_date)
    resp = client.patch(f"/appointments/{appt['booking_ref']}/cancel", json={"reason": ""})
    assert resp.status_code == 422