"""
Tests for appointment booking, cancellation, double-booking prevention,
status transitions, and role-based access control.
"""
from datetime import datetime, timedelta


FUTURE = (datetime.utcnow() + timedelta(days=1)).replace(microsecond=0)
FUTURE2 = (datetime.utcnow() + timedelta(days=1, hours=2)).replace(microsecond=0)
PAST = (datetime.utcnow() - timedelta(days=1)).replace(microsecond=0)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _book(client, doctor_id, patient_id, dt, headers):
    return client.post(
        "/api/v1/appointments",
        json={"doctor_id": doctor_id, "patient_id": patient_id, "datetime": _iso(dt)},
        headers=headers,
    )


class TestAppointmentCreation:
    def test_patient_can_book_own_appointment(
        self, client, patient_headers, patient_token, doctor_profile, patient_profile
    ):
        r = _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, patient_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["status"] == "scheduled"

    def test_patient_cannot_book_for_another_patient(
        self, client, patient_headers, doctor_profile, admin_headers
    ):
        """Patient trying to book using a different patient_id should be rejected."""
        # Create another patient
        from tests.conftest import _register, _login, _auth_header
        _register(client, "Other", "other@test.com", "password", "patient")
        other_token = _login(client, "other@test.com", "password")
        me = client.get("/api/v1/auth/me", headers=_auth_header(other_token))
        other_user_id = me.json()["id"]
        other_patient = client.post(
            "/api/v1/patients",
            json={"user_id": other_user_id, "age": 25},
            headers=admin_headers,
        ).json()

        r = _book(client, doctor_profile["id"], other_patient["id"], FUTURE, patient_headers)
        assert r.status_code == 403

    def test_admin_can_book_for_any_patient(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        r = _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        assert r.status_code == 201

    def test_past_appointment_rejected(
        self, client, patient_headers, doctor_profile, patient_profile
    ):
        r = _book(client, doctor_profile["id"], patient_profile["id"], PAST, patient_headers)
        assert r.status_code == 400
        assert "past" in r.json()["detail"].lower()

    def test_invalid_doctor_rejected(self, client, patient_headers, patient_profile):
        r = _book(client, 99999, patient_profile["id"], FUTURE, patient_headers)
        assert r.status_code == 404

    def test_invalid_patient_rejected(self, client, admin_headers, doctor_profile):
        r = _book(client, doctor_profile["id"], 99999, FUTURE, admin_headers)
        assert r.status_code == 404


class TestDoubleBooking:
    def test_double_booking_same_time_rejected(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        r = _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        assert r.status_code == 409

    def test_double_booking_within_slot_rejected(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        """Booking within 29 minutes of an existing appointment should fail."""
        from datetime import timedelta

        _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        near = FUTURE + timedelta(minutes=15)
        r = _book(client, doctor_profile["id"], patient_profile["id"], near, admin_headers)
        assert r.status_code == 409

    def test_booking_after_slot_duration_allowed(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        """Booking 30+ minutes after existing appointment should succeed."""
        from datetime import timedelta

        _book(client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        later = FUTURE + timedelta(minutes=30)
        r = _book(client, doctor_profile["id"], patient_profile["id"], later, admin_headers)
        assert r.status_code == 201

    def test_different_doctors_can_have_same_slot(
        self, client, admin_headers, patient_profile
    ):
        """Two different doctors can have appointments at the same time."""
        from tests.conftest import _register, _login, _auth_header

        # Create second doctor
        _register(client, "Dr. B", "drb@test.com", "password", "doctor")
        drb_token = _login(client, "drb@test.com", "password")
        drb_id = client.get("/api/v1/auth/me", headers=_auth_header(drb_token)).json()["id"]
        drb_profile = client.post(
            "/api/v1/doctors",
            json={"user_id": drb_id, "specialization": "Dermatology"},
            headers=admin_headers,
        ).json()

        # Create first doctor the standard way
        _register(client, "Dr. A", "dra@test.com", "password", "doctor")
        dra_token = _login(client, "dra@test.com", "password")
        dra_id = client.get("/api/v1/auth/me", headers=_auth_header(dra_token)).json()["id"]
        dra_profile = client.post(
            "/api/v1/doctors",
            json={"user_id": dra_id, "specialization": "Cardiology"},
            headers=admin_headers,
        ).json()

        r1 = _book(client, dra_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        r2 = _book(client, drb_profile["id"], patient_profile["id"], FUTURE, admin_headers)
        assert r1.status_code == 201
        assert r2.status_code == 201


class TestStatusTransitions:
    def _create_appointment(self, client, admin_headers, doctor_profile, patient_profile):
        return _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers
        ).json()

    def test_scheduled_to_completed(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "completed"},
            headers=admin_headers,
        )
        assert r.status_code == 200
        assert r.json()["status"] == "completed"

    def test_scheduled_to_cancelled(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "cancelled"},
            headers=admin_headers,
        )
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"

    def test_completed_cannot_go_back_to_scheduled(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "completed"},
            headers=admin_headers,
        )
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "scheduled"},
            headers=admin_headers,
        )
        assert r.status_code == 400

    def test_cancelled_cannot_be_completed(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "cancelled"},
            headers=admin_headers,
        )
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "completed"},
            headers=admin_headers,
        )
        assert r.status_code == 400

    def test_patient_cannot_update_status(
        self, client, admin_headers, patient_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "completed"},
            headers=patient_headers,
        )
        assert r.status_code == 403

    def test_doctor_can_update_status(
        self, client, admin_headers, doctor_headers, doctor_profile, patient_profile
    ):
        appt = self._create_appointment(client, admin_headers, doctor_profile, patient_profile)
        r = client.patch(
            f"/api/v1/appointments/{appt['id']}/status",
            json={"status": "completed"},
            headers=doctor_headers,
        )
        assert r.status_code == 200


class TestCancellation:
    def test_patient_can_cancel_own_appointment(
        self, client, admin_headers, patient_headers, doctor_profile, patient_profile
    ):
        appt = _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, patient_headers
        ).json()
        r = client.patch(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient_headers)
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"

    def test_patient_cannot_cancel_other_appointment(
        self, client, admin_headers, patient_headers, doctor_profile, patient_profile
    ):
        from tests.conftest import _register, _login, _auth_header

        _register(client, "P2", "p2@test.com", "password", "patient")
        p2_token = _login(client, "p2@test.com", "password")
        p2_id = client.get("/api/v1/auth/me", headers=_auth_header(p2_token)).json()["id"]
        p2_profile = client.post(
            "/api/v1/patients",
            json={"user_id": p2_id, "age": 20},
            headers=admin_headers,
        ).json()

        appt = _book(
            client, doctor_profile["id"], p2_profile["id"], FUTURE,
            _auth_header(_login(client, "p2@test.com", "password"))
        ).json()

        r = client.patch(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient_headers)
        assert r.status_code == 403

    def test_admin_can_cancel_any_appointment(
        self, client, admin_headers, patient_headers, doctor_profile, patient_profile
    ):
        """Admin should be able to cancel any appointment without ownership restriction."""
        appt = _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, patient_headers
        ).json()
        r = client.patch(f"/api/v1/appointments/{appt['id']}/cancel", headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["status"] == "cancelled"

    def test_cannot_cancel_already_cancelled(
        self, client, patient_headers, doctor_profile, patient_profile
    ):
        """Cancelling an already-cancelled appointment should fail."""
        appt = _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, patient_headers
        ).json()
        client.patch(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient_headers)
        r = client.patch(f"/api/v1/appointments/{appt['id']}/cancel", headers=patient_headers)
        assert r.status_code == 400


class TestAppointmentRBAC:
    def test_unauthenticated_cannot_list(self, client):
        r = client.get("/api/v1/appointments")
        assert r.status_code == 401

    def test_admin_can_delete(
        self, client, admin_headers, doctor_profile, patient_profile
    ):
        appt = _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, admin_headers
        ).json()
        r = client.delete(f"/api/v1/appointments/{appt['id']}", headers=admin_headers)
        assert r.status_code == 204

    def test_patient_cannot_delete(
        self, client, admin_headers, patient_headers, doctor_profile, patient_profile
    ):
        appt = _book(
            client, doctor_profile["id"], patient_profile["id"], FUTURE, patient_headers
        ).json()
        r = client.delete(f"/api/v1/appointments/{appt['id']}", headers=patient_headers)
        assert r.status_code == 403
