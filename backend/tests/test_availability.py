def test_availability_lists_full_day_when_nothing_booked(client, doctor, future_date):
    resp = client.get(
        f"/doctors/{doctor.id}/availability", params={"date": future_date.isoformat()}
    )
    assert resp.status_code == 200
    body = resp.json()
    # 08:00-18:00 in 30-min slots = 20 slots
    assert len(body["available_slots"]) == 20
    assert "08:00:00" in body["available_slots"]
    assert "17:30:00" in body["available_slots"]


def test_booked_slot_disappears_from_availability(
    client, doctor, service, patient_payload, future_date
):
    client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": service.id,
            "appointment_date": future_date.isoformat(),
            "start_time": "10:00:00",
            **patient_payload,
        },
    )
    resp = client.get(
        f"/doctors/{doctor.id}/availability", params={"date": future_date.isoformat()}
    )
    slots = resp.json()["available_slots"]
    assert "10:00:00" not in slots
    assert len(slots) == 19


def test_cancelling_frees_the_slot_again(
    client, doctor, service, patient_payload, future_date
):
    create = client.post(
        "/appointments",
        json={
            "doctor_id": doctor.id,
            "service_id": service.id,
            "appointment_date": future_date.isoformat(),
            "start_time": "10:00:00",
            **patient_payload,
        },
    )
    booking_ref = create.json()["booking_ref"]
    client.patch(f"/appointments/{booking_ref}/cancel", json={"reason": "no longer needed"})

    resp = client.get(
        f"/doctors/{doctor.id}/availability", params={"date": future_date.isoformat()}
    )
    assert "10:00:00" in resp.json()["available_slots"]


def test_availability_empty_on_doctors_day_off(client, doctor, db, future_date):
    from app.models.working_hours import WorkingHours

    db.query(WorkingHours).filter(WorkingHours.doctor_id == doctor.id).delete()
    db.commit()

    resp = client.get(
        f"/doctors/{doctor.id}/availability", params={"date": future_date.isoformat()}
    )
    assert resp.json()["available_slots"] == []


def test_availability_unknown_doctor_404(client, future_date):
    resp = client.get(
        "/doctors/9999/availability", params={"date": future_date.isoformat()}
    )
    assert resp.status_code == 404