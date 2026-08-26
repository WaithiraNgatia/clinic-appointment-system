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


def test_reschedule_success_frees_old_slot(
    client, doctor, service, patient_payload, future_date
):
    appt = _book(client, doctor, service, patient_payload, future_date, "10:00:00")

    resp = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "14:00:00"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["booking_ref"] == appt["booking_ref"]
    assert body["start_time"] == "14:00:00"
    assert body["reschedule_count"] == 1

    avail = client.get(
        f"/doctors/{doctor.id}/availability", params={"date": future_date.isoformat()}
    ).json()["available_slots"]
    assert "10:00:00" in avail
    assert "14:00:00" not in avail


def test_reschedule_validates_like_a_fresh_booking(
    client, doctor, service, patient_payload, future_date
):
    appt = _book(client, doctor, service, patient_payload, future_date, "10:00:00")
    resp = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "20:00:00"},
    )
    assert resp.status_code == 400
    assert "working hours" in resp.json()["detail"].lower()


def test_reschedule_into_already_booked_slot_returns_409(
    client, doctor, service, patient_payload, other_patient_payload, future_date
):
    appt_a = _book(client, doctor, service, patient_payload, future_date, "10:00:00")
    _book(client, doctor, service, other_patient_payload, future_date, "11:00:00")

    resp = client.patch(
        f"/appointments/{appt_a['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "11:00:00"},
    )
    assert resp.status_code == 409


def test_reschedule_a_cancelled_appointment_returns_409(
    client, doctor, service, patient_payload, future_date
):
    appt = _book(client, doctor, service, patient_payload, future_date, "10:00:00")
    client.patch(
        f"/appointments/{appt['booking_ref']}/cancel", json={"reason": "changed plans"}
    )

    resp = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "11:00:00"},
    )
    assert resp.status_code == 409
    assert "cancelled" in resp.json()["detail"].lower()


def test_reschedule_cap_enforced(client, doctor, service, patient_payload, future_date):
    appt = _book(client, doctor, service, patient_payload, future_date, "09:00:00")

    # MAX_RESCHEDULES = 2 — first two should succeed
    r1 = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "10:00:00"},
    )
    assert r1.status_code == 200
    assert r1.json()["reschedule_count"] == 1

    r2 = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "11:00:00"},
    )
    assert r2.status_code == 200
    assert r2.json()["reschedule_count"] == 2

    # Third attempt should be rejected
    r3 = client.patch(
        f"/appointments/{appt['booking_ref']}/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "12:00:00"},
    )
    assert r3.status_code == 409
    assert "rescheduled 2 times" in r3.json()["detail"]


def test_reschedule_unknown_booking_ref_returns_404(client, future_date):
    resp = client.patch(
        "/appointments/CLN-NOPE99/reschedule",
        json={"appointment_date": future_date.isoformat(), "start_time": "11:00:00"},
    )
    assert resp.status_code == 404