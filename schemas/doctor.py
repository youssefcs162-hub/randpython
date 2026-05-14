from typing import Optional

from pydantic import BaseModel

from schemas.user import UserOut


class DoctorCreate(BaseModel):
    user_id: int
    specialization: str


class DoctorUpdate(BaseModel):
    specialization: Optional[str] = None


class DoctorOut(BaseModel):
    id: int
    user_id: int
    specialization: str
    user: UserOut

    model_config = {"from_attributes": True}
