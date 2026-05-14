from sqlalchemy import Column, ForeignKey, Integer
from sqlalchemy.orm import relationship

from core.database import Base


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    age = Column(Integer, nullable=False)

    user = relationship("User", back_populates="patient")
    appointments = relationship(
        "Appointment", back_populates="patient", cascade="all, delete-orphan"
    )
