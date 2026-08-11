import os

files = {
    "requirements.txt": """fastapi==0.111.0
uvicorn==0.30.1
sqlalchemy==2.0.31
pydantic==2.8.2
requests==2.32.3
""",
    "database.py": """from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./carecloud_patients.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",
    "models.py": """import re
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
        if not re.match(r"^[a-zA-Z\\-']+$", v): raise ValueError('Invalid name format.')
        return v

    @field_validator('date_of_birth')
    def validate_dob(cls, v):
        if not re.match(r"^(0[1-9]|1[012])/(0[1-9]|[12][0-9]|3[01])/\\d{4}$", v): raise ValueError('Must be MM/DD/YYYY.')
        if datetime.strptime(v, "%m/%d/%Y").date() > date.today(): raise ValueError('DOB cannot be in the future.')
        return v

    @field_validator('sex')
    def validate_sex(cls, v):
        if v not in ["Male", "Female", "Other", "Decline to Answer"]: raise ValueError('Invalid sex.')
        return v

    @field_validator('phone_number', 'emergency_contact_phone')
    def validate_phone(cls, v):
        if v is None: return None
        if len(re.sub(r'\\D', '', v)) != 10: raise ValueError('Must be 10-digit US phone number.')
        return re.sub(r'\\D', '', v)

    @field_validator('state')
    def validate_state(cls, v):
        if not re.match(r"^[A-Z]{2}$", v): raise ValueError('Must be 2-letter state abbreviation.')
        return v

    @field_validator('zip_code')
    def validate_zip(cls, v):
        if not re.match(r"^\\d{5}(-\\d{4})?$", v): raise ValueError('Invalid ZIP format.')
        return v

    @field_validator('email')
    def validate_email(cls, v):
        if v and not re.match(r"^[^@]+@[^@]+\\.[^@]+$", v): raise ValueError('Invalid email.')
        return v
""",
    "main.py": """import uuid
import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI, Request, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import PatientDB, PatientCreate

Base.metadata.create_all(bind=engine)
app = FastAPI(title="CareCloud Voice AI API")

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    return {"data": None, "error": {"status_code": exc.status_code, "message": exc.detail}}

def seed_db(db: Session):
    if db.query(PatientDB).count() == 0:
        db.add(PatientDB(patient_id=str(uuid.uuid4()), first_name="John", last_name="Doe", date_of_birth="01/15/1980", sex="Male", phone_number="5551234567", address_line_1="123 Main St", city="Miami", state="FL", zip_code="33101"))
        db.commit()

@app.on_event("startup")
def startup(): 
    db = next(get_db())
    seed_db(db)
    db.close()

@app.get("/patients")
def get_patients(last_name: Optional[str] = Query(None), date_of_birth: Optional[str] = Query(None), phone_number: Optional[str] = Query(None), db: Session = Depends(get_db)):
    query = db.query(PatientDB).filter(PatientDB.deleted_at == None)
    if last_name: query = query.filter(PatientDB.last_name.ilike(f"%{last_name}%"))
    if date_of_birth: query = query.filter(PatientDB.date_of_birth == date_of_birth)
    if phone_number: query = query.filter(PatientDB.phone_number == phone_number)
    return {"data": [p.__dict__ for p in query.all()], "error": None}

@app.get("/patients/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    patient = db.query(PatientDB).filter(PatientDB.patient_id == patient_id, PatientDB.deleted_at == None).first()
    if not patient: raise HTTPException(status_code=404, detail="Patient not found.")
    return {"data": patient.__dict__, "error": None}

@app.post("/patients", status_code=201)
def create_patient(patient: PatientCreate, db: Session = Depends(get_db)):
    db_patient = PatientDB(patient_id=str(uuid.uuid4()), **patient.model_dump())
    db.add(db_patient); db.commit(); db.refresh(db_patient)
    return {"data": db_patient.__dict__, "error": None}

@app.put("/patients/{patient_id}")
def update_patient(patient_id: str, patient: PatientCreate, db: Session = Depends(get_db)):
    db_patient = db.query(PatientDB).filter(PatientDB.patient_id == patient_id, PatientDB.deleted_at == None).first()
    if not db_patient: raise HTTPException(status_code=404, detail="Patient not found.")
    for key, value in patient.model_dump().items(): setattr(db_patient, key, value)
    db_patient.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"data": db_patient.__dict__, "error": None}

@app.delete("/patients/{patient_id}")
def delete_patient(patient_id: str, db: Session = Depends(get_db)):
    db_patient = db.query(PatientDB).filter(PatientDB.patient_id == patient_id, PatientDB.deleted_at == None).first()
    if not db_patient: raise HTTPException(status_code=404, detail="Patient not found.")
    db_patient.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"data": None, "error": None}

@app.post("/vapi/webhook")
async def vapi_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.json()
    print(f"[{datetime.now(timezone.utc)}] VAPI WEBHOOK: {json.dumps(payload, indent=2)}")
    if payload.get("message", {}).get("type") == "function-call":
        func_name = payload["message"]["functionCall"]["name"]
        args = payload["message"]["functionCall"]["args"]
        if func_name == "save_patient_registration":
            try:
                patient_data = PatientCreate(**args)
                existing = db.query(PatientDB).filter(PatientDB.phone_number == patient_data.phone_number, PatientDB.deleted_at == None).first()
                if existing: return {"result": f"DuplicateFound: We already have a record for {existing.first_name} {existing.last_name}."}
                db_patient = PatientDB(patient_id=str(uuid.uuid4()), **patient_data.model_dump())
                db.add(db_patient); db.commit()
                return {"result": f"Success: Patient {patient_data.first_name} {patient_data.last_name} saved."}
            except Exception as e:
                return {"result": f"ValidationError: {str(e)}. Ask caller to correct."}
    return {"status": "received"}
""",
    "README.md": """# CareCloud Voice AI Agent\n\n## Live Endpoints\n* **Phone Number:** [INSERT YOUR VAPI PHONE NUMBER HERE]\n* **API Base URL:** [INSERT YOUR NGROK URL HERE]\n\n## Architecture\n1. **Telephony & Voice LLM (Vapi.ai):** Manages phone number, STT/TTS, and GPT-4o-mini.\n2. **Backend API (FastAPI):** Python REST API with Pydantic validation.\n3. **Database (SQLite):** Persistent DB using SQLAlchemy ORM.\n\n## Tech Stack Justification\n* **Vapi:** Abstracts WebRTC/WebSocket complexity, saving hours of dev time.\n* **Pydantic:** Enforces strict regex validation (DOB, Phone, ZIP) on the server side before DB insertion.\n* **Ngrok:** Instant secure tunnel for live review without cloud deploy delays.\n\n## Setup\n1. `pip install -r requirements.txt`\n2. `uvicorn main:app --reload`\n3. Seed data auto-inserts on startup.\n\n## Edge Cases\n* Invalid data (future DOB, 3-digit phone) triggers a Pydantic error that the LLM reads to the user for correction.\n* Duplicate phone numbers trigger a graceful "already registered" message.\n* Soft deletes used (`deleted_at` timestamp).\n"""
}

for filename, content in files.items():
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created {filename}")

print("\nAll files generated successfully in VS Code!")