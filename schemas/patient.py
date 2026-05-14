from typing import Optional

from pydantic import BaseModel, field_validator

from schemas.user import UserOut


class PatientCreate(BaseModel):
    user_id: int
    age: int

    @field_validator("age")
    @classmethod
    def age_must_be_positive(cls, v: int) -> int:
        if v <= 0 or v > 150:
            raise ValueError("Age must be between 1 and 150")
        return v


class PatientOut(BaseModel):
    id: int
    user_id: int
    age: int
    user: UserOut

    model_config = {"from_attributes": True}
