# Clinic Appointment Booking System

A REST API for a small clinic to manage doctor appointments — booking,
availability, cancellation, and rescheduling — built with FastAPI,
SQLAlchemy, and PostgreSQL (hosted on Supabase), deployed on Render with a
GitHub Actions CI/CD pipeline.

**Live API:** https://clinic-appointment-api-37ui.onrender.com

**Interactive docs:** https://clinic-appointment-api-37ui.onrender.com/docs — this is the intended way to explore and try every endpoint (booking, availability, cancel/reschedule, and the OTP-protected endpoints via the "Authorize" button).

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
| `Service` | e.g. "General Consultation" — `is_active` flag, same reasoning as Doctor |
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

Alembic manages schema migrations; pytest (42 tests) runs against a real
Postgres database, not mocks — including a dedicated concurrency test.

### Key decisions

| Decision | Reasoning |
|---|---|
| No patient login — phone-based dedup | Removes signup friction; the same phone number always resolves to the same `Patient` row across bookings |
| Opaque `patient_ref`/`booking_ref`, not raw database ids | Sequential integer ids are enumerable — a stranger could iterate `1, 2, 3…` and harvest other patients' data |
| OTP (email) required to view a patient's full appointment history | An opaque reference alone is a non-expiring bearer credential — if it ever leaks (screenshot, shared device), anyone holding it could see someone's entire schedule forever. OTP-issued sessions expire and require re-verification |
| Ownership check on `/patients/{patient_ref}/appointments` | A valid token only proves *who* is asking, not that they're asking about *themselves* — the endpoint explicitly checks the token's own patient matches the requested `patient_ref`, or returns 403 |
| Single-booking lookup/cancel/reschedule use only `booking_ref`, no extra auth | Same trust model as a guest-checkout order number — smaller blast radius than the full-history endpoint, so a lighter bar is reasonable |
| DB-level partial unique index for double-booking, not just an app-level check | An application-only "check, then insert" has a race window under concurrent requests. `UNIQUE(doctor_id, appointment_date, start_time) WHERE status='scheduled'` is the actual guarantee — verified with a real multi-threaded test |
| `status` as a CHECK-constrained string, not a native Postgres enum | Native enums are painful to alter later (`ALTER TYPE … ADD VALUE` has transaction restrictions); a CHECK constraint gives the same DB-level safety without that migration friction |
| Reschedule mutates the same appointment row | Keeps a stable `booking_ref` the patient can keep referencing; re-validated exactly like a fresh booking |
| Reschedule capped at 2 | Prevents indefinite date-shuffling while staying flexible; third attempt requires cancel + rebook |
| Appointment date/time stored as Africa/Nairobi civil time, not UTC | Single-city clinic — no multi-timezone need, and this avoids off-by-hours bugs converting back and forth. Any "is this in the past / within an hour" check explicitly converts current time to Nairobi first |
| `uv` + `pyproject.toml`, Alembic migrations | Modern, fast dependency management; explicit, versioned schema history rather than relying on `create_all()` |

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

## Ambiguous requirements — decisions made

- **"`GET /patients/{id}/appointments`" (original brief)** — implemented using
  the opaque `patient_ref` rather than the literal database id, and gated
  behind an OTP-verified session. The brief didn't specify an identifier
  format or auth model; given this returns a patient's full appointment
  history, we judged that exposing a raw sequential id and skipping
  verification was the wrong default, even though it means the endpoint
  can't be called with just a bare id.
- **Which Supabase connection type to use** — the "Direct connection" host
  resolves to an IPv6-only address, which fails outright on networks without
  working outbound IPv6 (this hit us during development). We use the
  **Session pooler** connection instead, which matches our app's
  connection-pooling pattern (a long-running process with its own
  SQLAlchemy pool, not many short-lived serverless connections) better than
  the Transaction pooler would.
- **Reschedule limit** — not specified in the original brief; we added a cap
  of 2 to prevent indefinite date-shuffling, based on how real clinics
  typically handle this.
- **Timezone** — the brief didn't specify one; we assumed a single-city
  clinic operating in Africa/Nairobi throughout.
- **Email requirement** — made required (not optional) specifically because
  it doubles as the OTP verification channel; without it, there'd be no
  universal way to verify identity for every patient.

---

## Trade-offs and known limitations

- **`completed`/`no_show` statuses exist in the schema but have no endpoints
  yet.** Marking a visit's outcome is inherently a staff action; without
  staff authentication (not yet built), exposing that transition would let
  any patient mark their own appointment however they like.
- **Real email delivery is optional, not finished.** The app defaults to
  logging OTP codes to server output (`ConsoleEmailSender`); a `ResendEmailSender`
  exists and activates automatically if `RESEND_API_KEY` is set, but this
  deployment doesn't have one configured. **To test the OTP flow on the
  live deployment**: call `POST /auth/otp/request`, then check Render's
  **Logs** tab (live/refreshed view) for a block starting with
  `--- EMAIL to ... ---` containing the 6-digit code. One real gotcha we
  hit building this: Python buffers stdout by default inside Docker
  containers, so `print()` output can silently never reach the log stream
  under light traffic — fixed with `ENV PYTHONUNBUFFERED=1` in the
  Dockerfile.
- **No separate staging/production database.** The live app and local
  development share the same Supabase "dev" project; a real production
  system would separate these.
- **Render's free tier** means the service may cold-start after a period of
  inactivity — the first request after a while can be slow.
- **Single timezone, single clinic.** `app/core/timezones.py` centralizes
  this assumption, so multi-branch support would mean adding a per-clinic
  timezone field and threading it through that one module rather than a
  rewrite.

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
(Session pooler connection string — see the note above on why not the direct connection.)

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

42 tests covering availability, booking validation, cancel, reschedule
(including the history trail and the reschedule cap), OTP auth, the
patient-ownership check, and a dedicated concurrency test proving the
database — not just application code — prevents double-booking.

---

## CI/CD

**Which branch triggers a deploy:** `main`. Specifically, a deploy only
happens on a **push to `main`** (i.e. after a PR is merged) — pull requests
into `main` run tests but never deploy.

**What the pipeline does** (`.github/workflows/ci-cd.yml`, at the repo
root, since `backend/` is a subfolder):

1. **`test` job** — runs on every PR into `main` and every push to `main`.
   Spins up a throwaway Postgres container in the GitHub Actions runner
   (not Supabase — faster, fully isolated), applies migrations, runs the
   full pytest suite.
2. **`deploy` job** — runs only on a push to `main`, and only if the `test`
   job succeeded (`needs: test`). It calls Render's deploy hook via `curl`,
   using a hook URL stored as the repository secret
   `RENDER_DEPLOY_HOOK_URL`.

Render's own auto-deploy-on-push is deliberately switched off
(`autoDeploy: false` in `render.yaml`) — deploys only ever happen through
this tested path, never from a raw, untested push.

Deployment itself uses Render's Docker runtime, pointed at
`backend/Dockerfile` via `dockerfilePath`/`dockerContext` in `render.yaml`,
since the Dockerfile lives in a subfolder rather than the repo root.