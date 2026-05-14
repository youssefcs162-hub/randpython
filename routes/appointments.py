from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import get_current_user, require_role
from schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatusUpdate,
    AppointmentUpdate,
)
from services import appointment_service

router = APIRouter(prefix="/api/v1/appointments", tags=["Appointments"])


@router.get("", response_model=List[AppointmentOut])
def list_appointments(
    doctor_id: Optional[int] = Query(None, description="Filter by doctor ID"),
    patient_id: Optional[int] = Query(None, description="Filter by patient ID"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    List appointments.
    - Admin: sees all
    - Doctor: forced to their own appointments
    - Patient: forced to their own appointments
    """
    role = current_user.role.value

    if role == "doctor":
        from models.doctor import Doctor

        doctor = db.query(Doctor).filter(Doctor.user_id == current_user.id).first()
        if doctor:
            doctor_id = doctor.id
    elif role == "patient":
        from models.patient import Patient

        patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
        if patient:
            patient_id = patient.id

    result = appointment_service.get_all_appointments(db, doctor_id=doctor_id, patient_id=patient_id)
    return result[skip: skip + limit]


@router.get("/{appt_id}", response_model=AppointmentOut)
def get_appointment(
    appt_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a specific appointment."""
    appt = appointment_service.get_appointment(db, appt_id)

    # Doctors can only see their own appointments
    role = current_user.role.value
    if role == "doctor":
        from models.doctor import Doctor

        doctor = db.query(Doctor).filter(Doctor.user_id == current_user.id).first()
        if not doctor or appt.doctor_id != doctor.id:
            from fastapi import HTTPException

            raise HTTPException(status_code=403, detail="Access denied")
    elif role == "patient":
        from models.patient import Patient

        patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
        if not patient or appt.patient_id != patient.id:
            from fastapi import HTTPException

            raise HTTPException(status_code=403, detail="Access denied")

    return appt


@router.post("", response_model=AppointmentOut, status_code=201)
def create_appointment(
    data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """
    Book an appointment.
    - Patient must book for themselves.
    - Admin can book for anyone.
    """
    role = current_user.role.value
    if role == "patient":
        from fastapi import HTTPException
        from models.patient import Patient

        patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
        if not patient or data.patient_id != patient.id:
            raise HTTPException(
                status_code=403, detail="Patients can only book appointments for themselves"
            )

    return appointment_service.create_appointment(db, data)


@router.put("/{appt_id}", response_model=AppointmentOut)
def update_appointment(
    appt_id: int,
    data: AppointmentUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin", "doctor")),
):
    """Update appointment details. Admin or Doctor only."""
    return appointment_service.update_appointment(db, appt_id, data)


@router.patch("/{appt_id}/status", response_model=AppointmentOut)
def update_status(
    appt_id: int,
    data: AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin", "doctor")),
):
    """Update appointment status. Admin or Doctor only.
    Valid transitions: scheduled → completed | cancelled
    """
    return appointment_service.update_appointment_status(db, appt_id, data)


@router.patch("/{appt_id}/cancel", response_model=AppointmentOut)
def cancel_appointment(
    appt_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_role("patient", "admin")),
):
    """Cancel an appointment. Patients can only cancel their own."""
    return appointment_service.cancel_appointment(db, appt_id, current_user.id)


@router.delete("/{appt_id}", status_code=204)
def delete_appointment(
    appt_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """Hard-delete an appointment. Admin only."""
    appointment_service.delete_appointment(db, appt_id)
