from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from models.enums import AppointmentStatus
from schemas.doctor import DoctorOut
from schemas.patient import PatientOut


class AppointmentCreate(BaseModel):
    doctor_id: int
    patient_id: int
    datetime: datetime


class AppointmentUpdate(BaseModel):
    doctor_id: Optional[int] = None
    patient_id: Optional[int] = None
    datetime: Optional[datetime] = None
    status: Optional[AppointmentStatus] = None


class AppointmentStatusUpdate(BaseModel):
    status: AppointmentStatus


class AppointmentOut(BaseModel):
    id: int
    doctor_id: int
    patient_id: int
    datetime: datetime
    status: AppointmentStatus

    model_config = {"from_attributes": True}


class AppointmentDetailOut(AppointmentOut):
    """
    Extended appointment response
    including nested doctor/patient details.
    """

    doctor: DoctorOut
    patient: PatientOut

    model_config = {"from_attributes": True}