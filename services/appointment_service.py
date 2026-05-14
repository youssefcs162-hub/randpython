from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import HTTPException
from loguru import logger
from sqlalchemy.orm import Session

from cache.redis_client import CACHE_KEYS, appointment_key, cache
from models.appointment import Appointment
from models.enums import AppointmentStatus
from models.doctor import Doctor
from models.patient import Patient

from schemas.appointment import (
    AppointmentCreate,
    AppointmentOut,
    AppointmentStatusUpdate,
    AppointmentUpdate,
)

# Appointment slot duration in minutes
SLOT_DURATION_MINUTES = 30

# Valid status transitions
VALID_TRANSITIONS = {
    AppointmentStatus.SCHEDULED: {
        AppointmentStatus.COMPLETED,
        AppointmentStatus.CANCELLED,
    },
    AppointmentStatus.COMPLETED: set(),
    AppointmentStatus.CANCELLED: set(),
}


def _serialize(appointments) -> List[dict]:
    return [
        AppointmentOut.model_validate(a).model_dump(mode="json")
        for a in appointments
    ]


def _invalidate_appointment_caches(*appt_ids: int):
    keys = [CACHE_KEYS["appointments"]] + [
        appointment_key(i) for i in appt_ids
    ]
    cache.delete(*keys)


def get_all_appointments(
    db: Session,
    doctor_id: Optional[int] = None,
    patient_id: Optional[int] = None,
) -> List[dict]:

    if doctor_id is None and patient_id is None:
        cached = cache.get(CACHE_KEYS["appointments"])

        if cached is not None:
            return cached

    query = db.query(Appointment)

    if doctor_id is not None:
        query = query.filter(
            Appointment.doctor_id == doctor_id
        )

    if patient_id is not None:
        query = query.filter(
            Appointment.patient_id == patient_id
        )

    appointments = query.all()

    result = _serialize(appointments)

    if doctor_id is None and patient_id is None:
        cache.set(CACHE_KEYS["appointments"], result)

    logger.info(
        f"[APPOINTMENT] Listed {len(result)} appointments"
    )

    return result


def get_appointment(
    db: Session,
    appt_id: int,
) -> Appointment:

    cached = cache.get(appointment_key(appt_id))

    if cached is not None:
        appt = (
            db.query(Appointment)
            .filter(Appointment.id == appt_id)
            .first()
        )

        if appt:
            return appt

    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appt_id)
        .first()
    )

    if not appt:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )

    cache.set(
        appointment_key(appt_id),
        AppointmentOut.model_validate(appt).model_dump(mode="json"),
    )

    return appt


def _check_doctor_availability(
    db: Session,
    doctor_id: int,
    appt_datetime: datetime,
    exclude_appt_id: Optional[int] = None,
):

    slot_start = appt_datetime - timedelta(
        minutes=SLOT_DURATION_MINUTES - 1
    )

    slot_end = appt_datetime + timedelta(
        minutes=SLOT_DURATION_MINUTES - 1
    )

    query = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status == AppointmentStatus.SCHEDULED,
        Appointment.datetime >= slot_start,
        Appointment.datetime <= slot_end,
    )

    if exclude_appt_id:
        query = query.filter(
            Appointment.id != exclude_appt_id
        )

    conflict = query.first()

    if conflict:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Doctor is already booked at "
                f"{conflict.datetime.isoformat()}."
            ),
        )


def create_appointment(
    db: Session,
    data: AppointmentCreate,
) -> Appointment:

    doctor = (
        db.query(Doctor)
        .filter(Doctor.id == data.doctor_id)
        .first()
    )

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found",
        )

    patient = (
        db.query(Patient)
        .filter(Patient.id == data.patient_id)
        .first()
    )

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found",
        )

    if data.datetime < datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail="Cannot book an appointment in the past",
        )

    _check_doctor_availability(
        db,
        data.doctor_id,
        data.datetime,
    )

    appt = Appointment(
        doctor_id=data.doctor_id,
        patient_id=data.patient_id,
        datetime=data.datetime,
        status=AppointmentStatus.SCHEDULED,
    )

    db.add(appt)

    db.commit()

    db.refresh(appt)

    _invalidate_appointment_caches(appt.id)

    logger.info(
        f"[APPOINTMENT] Created appointment id={appt.id}"
    )

    return appt


def update_appointment(
    db: Session,
    appt_id: int,
    data: AppointmentUpdate,
) -> Appointment:

    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appt_id)
        .first()
    )

    if not appt:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )

    updates = data.model_dump(exclude_none=True)

    new_datetime = updates.get(
        "datetime",
        appt.datetime,
    )

    new_doctor_id = updates.get(
        "doctor_id",
        appt.doctor_id,
    )

    if (
        "datetime" in updates
        or "doctor_id" in updates
    ):

        if new_datetime < datetime.utcnow():
            raise HTTPException(
                status_code=400,
                detail="Cannot set appointment in the past",
            )

        _check_doctor_availability(
            db,
            new_doctor_id,
            new_datetime,
            exclude_appt_id=appt_id,
        )

    if "status" in updates:

        new_status = updates["status"]

        allowed = VALID_TRANSITIONS.get(
            appt.status,
            set(),
        )

        if new_status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot transition from "
                    f"{appt.status} to {new_status}"
                ),
            )

    for k, v in updates.items():
        setattr(appt, k, v)

    db.commit()

    db.refresh(appt)

    _invalidate_appointment_caches(appt_id)

    return appt


def update_appointment_status(
    db: Session,
    appt_id: int,
    data: AppointmentStatusUpdate,
) -> Appointment:

    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appt_id)
        .first()
    )

    if not appt:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )

    allowed = VALID_TRANSITIONS.get(
        appt.status,
        set(),
    )

    if data.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail="Invalid status transition",
        )

    appt.status = data.status

    db.commit()

    db.refresh(appt)

    _invalidate_appointment_caches(appt_id)

    return appt


def cancel_appointment(
    db: Session,
    appt_id: int,
    requesting_user_id: int,
    is_admin: bool = False,
) -> Appointment:

    from models.patient import Patient as PatientModel

    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appt_id)
        .first()
    )

    if not appt:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )

    if not is_admin:

        patient = (
            db.query(PatientModel)
            .filter(PatientModel.id == appt.patient_id)
            .first()
        )

        if (
            not patient
            or patient.user_id != requesting_user_id
        ):
            raise HTTPException(
                status_code=403,
                detail="Access denied",
            )

    if appt.status != AppointmentStatus.SCHEDULED:
        raise HTTPException(
            status_code=400,
            detail="Appointment cannot be cancelled",
        )

    appt.status = AppointmentStatus.CANCELLED

    db.commit()

    db.refresh(appt)

    _invalidate_appointment_caches(appt_id)

    return appt


def delete_appointment(
    db: Session,
    appt_id: int,
):

    appt = (
        db.query(Appointment)
        .filter(Appointment.id == appt_id)
        .first()
    )

    if not appt:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found",
        )

    db.delete(appt)

    db.commit()

    _invalidate_appointment_caches(appt_id)

    logger.info(
        f"[APPOINTMENT] Deleted appt id={appt_id}"
    )