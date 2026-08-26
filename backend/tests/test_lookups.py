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


def test_get_single_booking_by_ref(client, doctor, service, patient_payload, future_date):
    appt = _book(client, doctor, service, patient_payload, future_date)
    resp = client.get(f"/appointments/{appt['booking_ref']}")
    assert resp.status_code == 200
    assert resp.json()["booking_ref"] == appt["booking_ref"]


def test_get_single_booking_unknown_ref_404(client):
    resp = client.get("/appointments/CLN-NOPE99")
    assert resp.status_code == 404


def test_mine_route_not_shadowed_by_booking_ref_route(client):
    # Regression guard: /appointments/mine must resolve to the dedicated
    # route, not be swallowed by /{booking_ref} treating "mine" as a ref.
    resp = client.get("/appointments/mine")
    assert resp.status_code == 401  # not 404 "booking ref 'mine' not found"


def test_list_doctors(client, doctor):
    resp = client.get("/doctors")
    assert resp.status_code == 200
    names = [d["full_name"] for d in resp.json()]
    assert doctor.full_name in names


def test_list_services(client, service):
    resp = client.get("/services")
    assert resp.status_code == 200
    names = [s["name"] for s in resp.json()]
    assert service.name in names