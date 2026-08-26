# Clinic Appointment Booking System

A REST API for a small clinic to manage doctor appointments — booking,
availability, cancellation, and rescheduling — built with FastAPI,
SQLAlchemy, and PostgreSQL (hosted on Supabase), deployed on Render with a
GitHub Actions CI/CD pipeline.

**Live API:** https://clinic-appointment-api-37ui.onrender.com (Swagger Docs) - explore and try every endpoint (booking, availability, cancel/reschedule, and the OTP-protected endpoints via the "Authorize" button).



**Demo frontend:** `frontend-demo.html` in this repo — open directly in a browser, no build step needed.

---

## Table of contents

- [System design](#system-design)
- [API endpoints](#api-endpoints)
- [Ambiguous requirements — decisions made](#ambiguous-requirements--decisions-made)
- [Trade-offs and known limitations](#trade-offs-and-known-limitations)
- [Running locally](#running-locally)
- [Running tests](#running-tests)
- [CI/CD](#cicd)

---

## System design

### Models

| Model | Purpose |
|---|---|
| `Doctor` | id, name, specialization, `is_active` (retire a doctor without deleting history) |
| `WorkingHours` | One row per (doctor, weekday) they work — lets doctors have different hours on different days |
| `Service` | e.g. "General Consultation" — `is_active` flag(retire a servir without deleting history)or |
| `Patient` | `patient_ref` (public opaque id), name, phone (unique, normalized — the dedup key), email (required) |
| `Appointment` | `booking_ref` (public opaque id), doctor/patient/service FKs, date + start/end time, `status` enum, `reschedule_count`, `cancellation_reason` |
| `AppointmentHistory` | One row per reschedule — previous and new date/time, for an audit trail |
| `OtpCode` | Short-lived, hashed, single-use email verification codes |
| `AuthSession` | Opaque token issued after OTP verification, backs "view my appointments" |

### Components

```
Client (Swagger / demo frontend / any HTTP client)
        |
        v
FastAPI routers (doctors, services, appointments, patients, auth)
        |
        v
Service layer (app/services) — validation pipeline, booking logic, OTP, email
        |
        v
SQLAlchemy ORM
        |
        v
PostgreSQL (Supabase)
```


---

## API endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/doctors` | none | List active doctors |
| `GET` | `/doctors/{id}/availability?date=` | none | Free 30-min slots for a doctor on a date |
| `GET` | `/services` | none | List active services |
| `POST` | `/appointments` | none | Book a slot (creates/reuses patient by phone) |
| `GET` | `/appointments/{booking_ref}` | none | View one booking |
| `PATCH` | `/appointments/{booking_ref}/cancel` | none | Cancel with a reason |
| `PATCH` | `/appointments/{booking_ref}/reschedule` | none | Move to a new slot (validated like a fresh booking) |
| `GET` | `/appointments/mine` | Bearer token | Upcoming appointments for the token's own patient |
| `GET` | `/patients/{patient_ref}/appointments` | Bearer token | Same as above, addressed by `patient_ref`; 403 if the token belongs to a different patient |
| `POST` | `/auth/otp/request` | none | Emails a 6-digit code (silent no-op for unregistered emails) |
> **Testing the OTP flow?** This deployment has no real email provider
> configured — verification codes are printed to the server's logs instead
> of emailed. After calling `POST /auth/otp/request`, check Render's Logs
> tab for a `--- EMAIL to ... ---` block containing the 6-digit code.

| `POST` | `/auth/otp/verify` | none | Exchanges a valid code for a session token |
| `GET` | `/health` | none | Liveness check |

---


---

## Running locally

**Prerequisites:** Python 3.13, [uv](https://docs.astral.sh/uv/), a Supabase
(or any Postgres) project for dev, and a second one for tests.

```bash
git clone https://github.com/WaithiraNgatia/clinic-appointment-system.git
cd clinic-appointment-system/backend
uv sync
```

Create `.env`:
```
DATABASE_URL=postgresql+psycopg://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
```
Apply migrations and seed reference data:
```bash
uv run alembic upgrade head
uv run python -m app.seed
```

Run the server:
```bash
uv run uvicorn app.main:app --reload
```
Visit `http://localhost:8000/docs`.

---

## Running tests

Create `backend/.env.test` pointing at a **separate** Supabase project —
tests call `Base.metadata.drop_all()` before every test, so this must never
point at real data:
```
DATABASE_URL=postgresql+psycopg://postgres.<test-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
```

```bash
uv run pytest -v
```


---

## CI/CD
`main` branch triggers a deploy,. A eploy only
happens on a **push to `main`** (i.e. after a PR is merged) — pull requests
into `main` run tests but never deploy.

**What the pipeline does** (`.github/workflows/ci-cd.yml`, at the repo
root,:

1. **`test` job** — runs on every PR into `main` and every push to `main',
  applies migrations, runs the
   full pytest suite.
2. **`deploy` job** — runs only on a push to `main`, and only if the `test`
   job succeeded, calls Render's deploy hook .

