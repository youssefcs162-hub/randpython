"""Tests for patient CRUD and access control."""


class TestPatientCRUD:
    def test_create_patient_as_admin(self, client, admin_headers, patient_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {patient_token}"})
        user_id = me.json()["id"]
        r = client.post(
            "/api/v1/patients",
            json={"user_id": user_id, "age": 35},
            headers=admin_headers,
        )
        assert r.status_code == 201
        data = r.json()
        assert data["age"] == 35

    def test_create_patient_wrong_role(self, client, admin_headers, doctor_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {doctor_token}"})
        user_id = me.json()["id"]
        r = client.post(
            "/api/v1/patients",
            json={"user_id": user_id, "age": 35},
            headers=admin_headers,
        )
        assert r.status_code == 400

    def test_patient_cannot_list_all_patients(self, client, patient_headers):
        r = client.get("/api/v1/patients", headers=patient_headers)
        assert r.status_code == 403

    def test_doctor_can_list_patients(self, client, doctor_headers):
        r = client.get("/api/v1/patients", headers=doctor_headers)
        assert r.status_code == 200

    def test_admin_can_list_patients(self, client, admin_headers):
        r = client.get("/api/v1/patients", headers=admin_headers)
        assert r.status_code == 200

    def test_patient_can_view_own_record(self, client, patient_headers, patient_profile):
        r = client.get(f"/api/v1/patients/{patient_profile['id']}", headers=patient_headers)
        assert r.status_code == 200

    def test_invalid_age(self, client, admin_headers, patient_token):
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {patient_token}"})
        user_id = me.json()["id"]
        r = client.post(
            "/api/v1/patients",
            json={"user_id": user_id, "age": -5},
            headers=admin_headers,
        )
        assert r.status_code == 422

    def test_delete_patient_as_admin(self, client, admin_headers, patient_profile):
        r = client.delete(f"/api/v1/patients/{patient_profile['id']}", headers=admin_headers)
        assert r.status_code == 204

    def test_get_nonexistent_patient(self, client, admin_headers):
        r = client.get("/api/v1/patients/99999", headers=admin_headers)
        assert r.status_code == 404


class TestPatientUpdate:
    def test_admin_can_update_patient_age(self, client, admin_headers, patient_profile):
        r = client.put(
            f"/api/v1/patients/{patient_profile['id']}",
            json={"age": 45},
            headers=admin_headers,
        )
        assert r.status_code == 200
        assert r.json()["age"] == 45

    def test_patient_can_update_own_age(self, client, patient_headers, patient_profile):
        r = client.put(
            f"/api/v1/patients/{patient_profile['id']}",
            json={"age": 28},
            headers=patient_headers,
        )
        assert r.status_code == 200
        assert r.json()["age"] == 28

    def test_doctor_cannot_update_patient(self, client, doctor_headers, patient_profile):
        r = client.put(
            f"/api/v1/patients/{patient_profile['id']}",
            json={"age": 50},
            headers=doctor_headers,
        )
        assert r.status_code == 403

    def test_update_patient_invalid_age(self, client, admin_headers, patient_profile):
        r = client.put(
            f"/api/v1/patients/{patient_profile['id']}",
            json={"age": 200},
            headers=admin_headers,
        )
        assert r.status_code == 422

    def test_update_nonexistent_patient(self, client, admin_headers):
        r = client.put("/api/v1/patients/99999", json={"age": 30}, headers=admin_headers)
        assert r.status_code == 404
