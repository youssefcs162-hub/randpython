from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core.database import get_db
from core.security import get_current_user, require_role
from schemas.doctor import DoctorCreate, DoctorOut, DoctorUpdate
from services import doctor_service

router = APIRouter(prefix="/api/v1/doctors", tags=["Doctors"])


@router.get("", response_model=List[DoctorOut])
def list_doctors(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Max records to return"),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """List all doctors. Accessible to all authenticated users."""
    result = doctor_service.get_all_doctors(db)
    return result[skip: skip + limit]


@router.get("/{doctor_id}", response_model=DoctorOut)
def get_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    """Get a specific doctor by ID."""
    return doctor_service.get_doctor(db, doctor_id)


@router.post("", response_model=DoctorOut, status_code=201)
def create_doctor(
    data: DoctorCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """Create a doctor profile. Admin only."""
    return doctor_service.create_doctor(db, data)


@router.put("/{doctor_id}", response_model=DoctorOut)
def update_doctor(
    doctor_id: int,
    data: DoctorUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin", "doctor")),
):
    """Update a doctor's profile. Admin or Doctor."""
    return doctor_service.update_doctor(db, doctor_id, data)


@router.delete("/{doctor_id}", status_code=204)
def delete_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """Delete a doctor. Admin only."""
    doctor_service.delete_doctor(db, doctor_id)
