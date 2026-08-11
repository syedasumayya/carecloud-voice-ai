import re
from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import Column, String, DateTime
from pydantic import BaseModel, field_validator, Field
from database import Base

class PatientDB(Base):
    __tablename__ = "patients"
    patient_id = Column(String(36), primary_key=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    date_of_birth = Column(String(10), nullable=False)
    sex = Column(String(20), nullable=False)
    phone_number = Column(String(10), nullable=False)
    email = Column(String(255), nullable=True)
    address_line_1 = Column(String(255), nullable=False)
    address_line_2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False)
    state = Column(String(2), nullable=False)
    zip_code = Column(String(10), nullable=False)
    insurance_provider = Column(String(255), nullable=True)
    insurance_member_id = Column(String(255), nullable=True)
    preferred_language = Column(String(50), nullable=True, default="English")
    emergency_contact_name = Column(String(100), nullable=True)
    emergency_contact_phone = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = Column(DateTime, nullable=True)

class PatientCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=50)
    last_name: str = Field(..., min_length=1, max_length=50)
    date_of_birth: str
    sex: str
    phone_number: str
    address_line_1: str
    city: str = Field(..., max_length=100)
    state: str = Field(..., min_length=2, max_length=2)
    zip_code: str
    email: Optional[str] = None
    address_line_2: Optional[str] = None
    insurance_provider: Optional[str] = None
    insurance_member_id: Optional[str] = None
    preferred_language: Optional[str] = "English"
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None

    @field_validator('first_name', 'last_name')
    def validate_names(cls, v):
        if not re.match(r"^[a-zA-Z\-']+$", v): raise ValueError('Invalid name format.')
        return v

    @field_validator('date_of_birth')
    def validate_dob(cls, v):
        if not re.match(r"^(0[1-9]|1[012])/(0[1-9]|[12][0-9]|3[01])/\d{4}$", v): raise ValueError('Must be MM/DD/YYYY.')
        if datetime.strptime(v, "%m/%d/%Y").date() > date.today(): raise ValueError('DOB cannot be in the future.')
        return v

    @field_validator('sex')
    def validate_sex(cls, v):
        if v not in ["Male", "Female", "Other", "Decline to Answer"]: raise ValueError('Invalid sex.')
        return v

    @field_validator('phone_number', 'emergency_contact_phone')
    def validate_phone(cls, v):
        if v is None: return None
        if len(re.sub(r'\D', '', v)) != 10: raise ValueError('Must be 10-digit US phone number.')
        return re.sub(r'\D', '', v)

    @field_validator('state')
    def validate_state(cls, v):
        if not re.match(r"^[A-Z]{2}$", v): raise ValueError('Must be 2-letter state abbreviation.')
        return v

    @field_validator('zip_code')
    def validate_zip(cls, v):
        if not re.match(r"^\d{5}(-\d{4})?$", v): raise ValueError('Invalid ZIP format.')
        return v

    @field_validator('email')
    def validate_email(cls, v):
        if v and not re.match(r"^[^@]+@[^@]+\.[^@]+$", v): raise ValueError('Invalid email.')
        return v
