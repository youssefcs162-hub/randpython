"""Tests for authentication: registration, login, JWT, /me endpoint."""
import pytest


class TestRegistration:
    def test_register_patient_success(self, client):
        r = client.post(
            "/api/v1/auth/register",
            json={"name": "Alice", "email": "alice@test.com", "password": "secret123", "role": "patient"},
        )
        assert r.status_code == 201
        data = r.json()
        assert "access_token" in data
        assert data["user"]["email"] == "alice@test.com"
        assert data["user"]["role"] == "patient"

    def test_register_doctor_success(self, client):
        r = client.post(
            "/api/v1/auth/register",
            json={"name": "Dr. House", "email": "house@test.com", "password": "secret123", "role": "doctor"},
        )
        assert r.status_code == 201
        assert r.json()["user"]["role"] == "doctor"

    def test_register_admin_success(self, client):
        r = client.post(
            "/api/v1/auth/register",
            json={"name": "Admin", "email": "admin@test.com", "password": "secret123", "role": "admin"},
        )
        assert r.status_code == 201

    def test_register_duplicate_email(self, client):
        payload = {"name": "Alice", "email": "alice@test.com", "password": "secret123"}
        client.post("/api/v1/auth/register", json=payload)
        r = client.post("/api/v1/auth/register", json=payload)
        assert r.status_code == 400
        assert "already registered" in r.json()["detail"]

    def test_register_invalid_email(self, client):
        r = client.post(
            "/api/v1/auth/register",
            json={"name": "Alice", "email": "not-an-email", "password": "secret123"},
        )
        assert r.status_code == 422

    def test_register_short_password(self, client):
        r = client.post(
            "/api/v1/auth/register",
            json={"name": "Alice", "email": "alice@test.com", "password": "abc"},
        )
        assert r.status_code == 422


class TestLogin:
    def test_login_success(self, client):
        client.post(
            "/api/v1/auth/register",
            json={"name": "Alice", "email": "alice@test.com", "password": "secret123"},
        )
        r = client.post("/api/v1/auth/login", json={"email": "alice@test.com", "password": "secret123"})
        assert r.status_code == 200
        assert "access_token" in r.json()
        assert r.json()["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        client.post(
            "/api/v1/auth/register",
            json={"name": "Alice", "email": "alice@test.com", "password": "secret123"},
        )
        r = client.post("/api/v1/auth/login", json={"email": "alice@test.com", "password": "wrongpassword"})
        assert r.status_code == 401

    def test_login_unknown_email(self, client):
        r = client.post("/api/v1/auth/login", json={"email": "nobody@test.com", "password": "secret123"})
        assert r.status_code == 401


class TestJWT:
    def test_me_with_valid_token(self, client, patient_token):
        r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {patient_token}"})
        assert r.status_code == 200
        data = r.json()
        assert data["email"] == "patient@test.com"
        assert data["role"] == "patient"

    def test_me_without_token(self, client):
        r = client.get("/api/v1/auth/me")
        assert r.status_code == 401

    def test_me_with_invalid_token(self, client):
        r = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"})
        assert r.status_code == 401

    def test_me_with_malformed_header(self, client):
        r = client.get("/api/v1/auth/me", headers={"Authorization": "NotBearer abc"})
        assert r.status_code == 401
