"""
Shared pytest fixtures for the Hospital Appointment System test suite.
Uses an in-memory SQLite database and overrides the Redis cache so
tests run with zero external dependencies.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import MagicMock

# ── In-memory SQLite for tests ────────────────────────────────────────────────
TEST_DB_URL = "sqlite:///./test_hospital.db"

test_engine = create_engine(
    TEST_DB_URL, connect_args={"check_same_thread": False}
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


# ── Patch Redis before importing app ─────────────────────────────────────────
import cache.redis_client as _redis_mod  # noqa: E402

_mock_cache = MagicMock()
_mock_cache.get.return_value = None
_mock_cache.set.return_value = True
_mock_cache.delete.return_value = True
_mock_cache.available = False
_redis_mod.cache = _mock_cache


# ── Import app after patching ─────────────────────────────────────────────────
from core.database import Base, get_db  # noqa: E402
from main import app  # noqa: E402


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function", autouse=True)
def reset_db():
    """Drop and recreate all tables before each test for isolation."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    return TestClient(app)


# ── Helper factories ──────────────────────────────────────────────────────────

def _register(client, name, email, password, role="patient"):
    r = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _login(client, email, password):
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _auth_header(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_token(client):
    _register(client, "Admin User", "admin@test.com", "adminpass", "admin")
    return _login(client, "admin@test.com", "adminpass")


@pytest.fixture
def doctor_token(client):
    _register(client, "Dr. Smith", "doctor@test.com", "doctorpass", "doctor")
    return _login(client, "doctor@test.com", "doctorpass")


@pytest.fixture
def patient_token(client):
    _register(client, "John Doe", "patient@test.com", "patientpass", "patient")
    return _login(client, "patient@test.com", "patientpass")


@pytest.fixture
def admin_headers(admin_token):
    return _auth_header(admin_token)


@pytest.fixture
def doctor_headers(doctor_token):
    return _auth_header(doctor_token)


@pytest.fixture
def patient_headers(patient_token):
    return _auth_header(patient_token)


@pytest.fixture
def doctor_profile(client, admin_headers, doctor_token):
    """Create a Doctor profile for the registered doctor user."""
    # Get doctor user id
    me = client.get("/api/v1/auth/me", headers=_auth_header(doctor_token))
    doctor_user_id = me.json()["id"]
    r = client.post(
        "/api/v1/doctors",
        json={"user_id": doctor_user_id, "specialization": "Cardiology"},
        headers=admin_headers,
    )
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def patient_profile(client, admin_headers, patient_token):
    """Create a Patient profile for the registered patient user."""
    me = client.get("/api/v1/auth/me", headers=_auth_header(patient_token))
    patient_user_id = me.json()["id"]
    r = client.post(
        "/api/v1/patients",
        json={"user_id": patient_user_id, "age": 30},
        headers=admin_headers,
    )
    assert r.status_code == 201, r.text
    return r.json()
