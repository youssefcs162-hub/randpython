# 🏥 Hospital Appointment System

A production-ready **FastAPI** backend for managing hospital appointments with:

- **JWT Authentication** (OAuth2 Bearer)
- **Role-Based Access Control** (Admin / Doctor / Patient)
- **Redis Caching** — Cache-Aside pattern with TTL and invalidation
- **Business Logic** — double-booking prevention, status machine, past-date guard
- **Structured Logging** via Loguru (stdout + rotating file)
- **Monitoring Dashboard** — custom `/dashboard` UI + `/api/v1/monitoring/stats`
- **Full pytest suite** — auth, CRUD, RBAC, edge cases, business logic
- **Docker-ready** — one command to start everything

---

## Project Structure

```
project/
├── main.py                  # FastAPI app + middleware + exception handlers
├── core/
│   ├── config.py            # Settings via pydantic-settings / .env
│   ├── database.py          # SQLAlchemy engine, session, Base
│   ├── security.py          # JWT creation, validation, RBAC dependency
│   └── logging.py           # Loguru configuration + request logger
├── models/                  # SQLAlchemy ORM models
│   ├── user.py              # User + UserRole enum
│   ├── doctor.py
│   ├── patient.py
│   └── appointment.py       # Appointment + AppointmentStatus enum
├── schemas/                 # Pydantic request/response schemas
│   ├── user.py
│   ├── doctor.py
│   ├── patient.py           # Includes PatientUpdate for PUT endpoint
│   └── appointment.py
├── routes/                  # FastAPI routers
│   ├── auth.py              # /register, /login, /me
│   ├── doctors.py
│   ├── patients.py          # Full CRUD including PUT
│   ├── appointments.py
│   └── monitoring.py        # /stats, /health
├── services/                # Business logic (DB-layer calls)
│   ├── auth_service.py
│   ├── doctor_service.py
│   ├── patient_service.py   # Includes update_patient
│   └── appointment_service.py
├── cache/
│   └── redis_client.py      # RedisCache wrapper (graceful no-op fallback)
├── monitoring/
│   └── metrics.py           # In-memory MetricsCollector
├── frontend/
│   ├── index.html           # Landing page with quick links
│   └── dashboard.html       # Admin monitoring dashboard (SPA)
├── tests/
│   ├── conftest.py          # Fixtures, DB override, mock cache
│   ├── test_auth.py
│   ├── test_doctors.py
│   ├── test_patients.py     # Includes PUT/update tests
│   └── test_appointments.py # Includes admin cancel, double-booking, status machine
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── pytest.ini
```

---

## Team Roles

| Role | Permissions |
|---|---|
| **admin** | Full access — create/update/delete any resource; view all records; cancel any appointment |
| **doctor** | View own appointments; update appointment status; update own doctor profile; list patients |
| **patient** | Book/cancel own appointments; view/update own records |

---

## Environment Variables

Copy `.env.example` to `.env` and adjust values:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./hospital.db` | SQLAlchemy connection string |
| `SECRET_KEY` | *(change me!)* | JWT signing secret — use 32+ random chars |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (24 h) |
| `REDIS_HOST` | `localhost` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_PASSWORD` | *(none)* | Redis auth password |
| `CACHE_TTL` | `300` | Cache TTL in seconds |

---

## Local Setup

```bash
cd project
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Edit SECRET_KEY
uvicorn main:app --reload
```

| URL | Description |
|---|---|
| http://localhost:8000 | Landing page |
| http://localhost:8000/api/docs | Swagger UI |
| http://localhost:8000/api/redoc | ReDoc |
| http://localhost:8000/dashboard | Admin monitoring dashboard |
| http://localhost:8000/health | Health check |

---

## Running with Docker

```bash
docker compose up --build
```

Services started: **api** (port 8000) and **redis** (port 6379). SQLite DB and logs are persisted via volumes.

---

## Running Redis Standalone

```bash
# Docker
docker run -d --name redis -p 6379:6379 redis:7-alpine
```

Redis is **optional** — the app falls back to no-cache mode if Redis is unavailable.

---

## Running Tests

Tests use in-memory SQLite and mocked Redis — no external services needed.

```bash
pytest -v
pytest tests/test_appointments.py -v   # Specific file
pytest -v -s                           # With stdout
```

---

## Monitoring Dashboard

1. Start the API
2. Open http://localhost:8000/dashboard
3. Log in with an **admin** account
4. Metrics auto-refresh every 10 seconds

Admin-only API endpoint:
```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/monitoring/stats
```

---

## API Endpoints

### Auth
| Method | Path | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/auth/register` | Register (role: admin/doctor/patient) | Public |
| POST | `/api/v1/auth/login` | Login → JWT token | Public |
| GET | `/api/v1/auth/me` | Current user profile | Any |

### Doctors
| Method | Path | Description | Roles |
|---|---|---|---|
| GET | `/api/v1/doctors` | List doctors | Any |
| GET | `/api/v1/doctors/{id}` | Get doctor | Any |
| POST | `/api/v1/doctors` | Create doctor profile | Admin |
| PUT | `/api/v1/doctors/{id}` | Update specialization | Admin, Doctor |
| DELETE | `/api/v1/doctors/{id}` | Delete doctor | Admin |

### Patients
| Method | Path | Description | Roles |
|---|---|---|---|
| GET | `/api/v1/patients` | List patients | Admin, Doctor |
| GET | `/api/v1/patients/{id}` | Get patient | Admin, Doctor, own Patient |
| POST | `/api/v1/patients` | Create patient profile | Admin, Patient |
| PUT | `/api/v1/patients/{id}` | Update age | Admin, own Patient |
| DELETE | `/api/v1/patients/{id}` | Delete patient | Admin |

### Appointments
| Method | Path | Description | Roles |
|---|---|---|---|
| GET | `/api/v1/appointments` | List (role-scoped) | Any |
| GET | `/api/v1/appointments/{id}` | Get (role-scoped) | Any |
| POST | `/api/v1/appointments` | Book appointment | Any (patient = own) |
| PUT | `/api/v1/appointments/{id}` | Update details | Admin, Doctor |
| PATCH | `/api/v1/appointments/{id}/status` | Change status | Admin, Doctor |
| PATCH | `/api/v1/appointments/{id}/cancel` | Cancel | Patient (own), Admin |
| DELETE | `/api/v1/appointments/{id}` | Hard delete | Admin |

### Monitoring
| Method | Path | Description | Roles |
|---|---|---|---|
| GET | `/api/v1/monitoring/stats` | API metrics | Admin |
| GET | `/api/v1/monitoring/health` | Health check | Public |
| GET | `/health` | App health + version | Public |

---

## Business Rules

- Appointments cannot be booked in the **past**
- Doctor slots are **30 minutes** — overlapping bookings return `409 Conflict`
- Status transitions: `scheduled → completed | cancelled` only (no reversal)
- `completed` and `cancelled` are **terminal states**
- Patients can only view/cancel **their own** appointments
- Doctors only see their **own** assigned appointments
- Admin has **full access** to all resources

---

## Built With

FastAPI · SQLAlchemy · Pydantic v2 · python-jose · passlib/bcrypt · Redis · Loguru · pytest
