from typing import List

from fastapi import HTTPException
from loguru import logger
from sqlalchemy.orm import Session

from cache.redis_client import CACHE_KEYS, cache, patient_key
from models.patient import Patient
from models.user import User, UserRole
from schemas.patient import PatientCreate, PatientOut


def _serialize(patients) -> List[dict]:
    return [PatientOut.model_validate(p).model_dump(mode="json") for p in patients]


def get_all_patients(db: Session) -> List[dict]:
    cached = cache.get(CACHE_KEYS["patients"])
    if cached is not None:
        return cached
    patients = db.query(Patient).all()
    result = _serialize(patients)
    cache.set(CACHE_KEYS["patients"], result)
    logger.info(f"[PATIENT] Listed {len(result)} patients")
    return result


def get_patient(db: Session, patient_id: int) -> Patient:
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


def create_patient(db: Session, data: PatientCreate) -> Patient:
    # Validate user exists and has patient role
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.patient:
        raise HTTPException(status_code=400, detail="User must have 'patient' role")

    # Check not already a patient
    existing = db.query(Patient).filter(Patient.user_id == data.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="User is already a patient")

    patient = Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    cache.delete(CACHE_KEYS["patients"])
    logger.info(f"[PATIENT] Created patient id={patient.id} user_id={patient.user_id}")
    return patient


def delete_patient(db: Session, patient_id: int):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    db.delete(patient)
    db.commit()
    cache.delete(CACHE_KEYS["patients"], patient_key(patient_id))
    logger.info(f"[PATIENT] Deleted patient id={patient_id}")
