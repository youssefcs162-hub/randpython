"""Tests for the doctors CRUD endpoints and role-based access."""


class TestDoctorCRUD:
    def test_list_doctors_authenticated(self, client, patient_headers):
        r = client.get("/api/v1/doctors", headers=patient_headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_list_doctors_unauthenticated(self, client):
        r = client.get("/api/v1/doctors")
        assert r.status_code == 401

    def test_create_doctor_as_admin(self, client, admin_headers, doctor_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {doctor_token}"})
        doctor_user_id = me.json()["id"]
        r = client.post(
            "/api/v1/doctors",
            json={"user_id": doctor_user_id, "specialization": "Neurology"},
            headers=admin_headers,
        )
        assert r.status_code == 201
        data = r.json()
        assert data["specialization"] == "Neurology"
        assert data["user"]["role"] == "doctor"

    def test_create_doctor_as_patient_forbidden(self, client, patient_headers, doctor_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {doctor_token}"})
        doctor_user_id = me.json()["id"]
        r = client.post(
            "/api/v1/doctors",
            json={"user_id": doctor_user_id, "specialization": "Neurology"},
            headers=patient_headers,
        )
        assert r.status_code == 403

    def test_create_doctor_wrong_role(self, client, admin_headers, patient_token):
        """Cannot create a doctor profile for a user with patient role."""
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {patient_token}"})
        patient_user_id = me.json()["id"]
        r = client.post(
            "/api/v1/doctors",
            json={"user_id": patient_user_id, "specialization": "Neurology"},
            headers=admin_headers,
        )
        assert r.status_code == 400

    def test_get_doctor_by_id(self, client, admin_headers, doctor_profile):
        r = client.get(f"/api/v1/doctors/{doctor_profile['id']}", headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["id"] == doctor_profile["id"]

    def test_get_doctor_not_found(self, client, admin_headers):
        r = client.get("/api/v1/doctors/99999", headers=admin_headers)
        assert r.status_code == 404

    def test_update_doctor_specialization(self, client, admin_headers, doctor_profile):
        r = client.put(
            f"/api/v1/doctors/{doctor_profile['id']}",
            json={"specialization": "Oncology"},
            headers=admin_headers,
        )
        assert r.status_code == 200
        assert r.json()["specialization"] == "Oncology"

    def test_delete_doctor_as_admin(self, client, admin_headers, doctor_profile):
        r = client.delete(f"/api/v1/doctors/{doctor_profile['id']}", headers=admin_headers)
        assert r.status_code == 204

    def test_delete_doctor_as_patient_forbidden(self, client, patient_headers, doctor_profile):
        r = client.delete(f"/api/v1/doctors/{doctor_profile['id']}", headers=patient_headers)
        assert r.status_code == 403

    def test_duplicate_doctor_rejected(self, client, admin_headers, doctor_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {doctor_token}"})
        doctor_user_id = me.json()["id"]
        payload = {"user_id": doctor_user_id, "specialization": "Cardiology"}
        client.post("/api/v1/doctors", json=payload, headers=admin_headers)
        r = client.post("/api/v1/doctors", json=payload, headers=admin_headers)
        assert r.status_code == 400
