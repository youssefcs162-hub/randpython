from typing import List

from fastapi import HTTPException
from loguru import logger
from sqlalchemy.orm import Session

from cache.redis_client import CACHE_KEYS, cache, doctor_key
from models.doctor import Doctor
from models.user import User, UserRole
from schemas.doctor import DoctorCreate, DoctorOut, DoctorUpdate


def _serialize(doctors) -> List[dict]:
    return [DoctorOut.model_validate(d).model_dump(mode="json") for d in doctors]


def get_all_doctors(db: Session) -> List[dict]:
    cached = cache.get(CACHE_KEYS["doctors"])
    if cached is not None:
        return cached
    doctors = db.query(Doctor).all()
    result = _serialize(doctors)
    cache.set(CACHE_KEYS["doctors"], result)
    logger.info(f"[DOCTOR] Listed {len(result)} doctors")
    return result


def get_doctor(db: Session, doctor_id: int) -> Doctor:
    cached = cache.get(doctor_key(doctor_id))
    if cached is not None:
        # Return a Pydantic-validated object so callers can use .specialization etc.
        return cached

    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    cache.set(doctor_key(doctor_id), DoctorOut.model_validate(doctor).model_dump(mode="json"))
    return doctor


def create_doctor(db: Session, data: DoctorCreate) -> Doctor:
    # Validate user exists and has doctor role
    user = db.query(User).filter(User.id == data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.role != UserRole.doctor:
        raise HTTPException(status_code=400, detail="User must have 'doctor' role")

    # Check not already a doctor
    existing = db.query(Doctor).filter(Doctor.user_id == data.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="User is already a doctor")

    doctor = Doctor(**data.model_dump())
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    # Invalidate list cache
    cache.delete(CACHE_KEYS["doctors"])
    logger.info(f"[DOCTOR] Created doctor id={doctor.id} user_id={doctor.user_id}")
    return doctor


def update_doctor(db: Session, doctor_id: int, data: DoctorUpdate) -> Doctor:
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    for k, v in data.model_dump(exclude_none=True).items():
        setattr(doctor, k, v)
    db.commit()
    db.refresh(doctor)
    cache.delete(CACHE_KEYS["doctors"], doctor_key(doctor_id))
    logger.info(f"[DOCTOR] Updated doctor id={doctor_id}")
    return doctor


def delete_doctor(db: Session, doctor_id: int):
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    db.delete(doctor)
    db.commit()
    cache.delete(CACHE_KEYS["doctors"], doctor_key(doctor_id))
    logger.info(f"[DOCTOR] Deleted doctor id={doctor_id}")
