from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import get_current_user, require_role
from schemas.patient import PatientCreate, PatientOut
from services import patient_service

router = APIRouter(prefix="/api/v1/patients", tags=["Patients"])


@router.get("", response_model=List[PatientOut])
def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _=Depends(require_role("admin", "doctor")),
):
    """List all patients. Admin or Doctor only."""
    result = patient_service.get_all_patients(db)
    return result[skip: skip + limit]


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    """Get a specific patient. Admin/Doctor see all; Patient sees own record."""
    patient = patient_service.get_patient(db, patient_id)
    if current_user.role.value == "patient" and patient.user_id != current_user.id:
        from fastapi import HTTPException

        raise HTTPException(status_code=403, detail="You can only view your own record")
    return patient


@router.post("", response_model=PatientOut, status_code=201)
def create_patient(
    data: PatientCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin", "patient")),
):
    """Create a patient profile. Admin or the patient themselves."""
    return patient_service.create_patient(db, data)


@router.delete("/{patient_id}", status_code=204)
def delete_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """Delete a patient. Admin only."""
    patient_service.delete_patient(db, patient_id)
