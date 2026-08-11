import uuid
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
    tool_data = payload.get("message", {}).get("functionCall") or payload.get("message", {}).get("toolCall")
    if tool_data:
        func_name = tool_data.get("name")
        args = tool_data.get("args", {})
        if func_name == "save_patient_registration":
            try:
                raw_data = args.get("patient_data", "{}")
                if isinstance(raw_data, str):
                    raw_data = json.loads(raw_data)
                patient_data = PatientCreate(**raw_data)
                existing = db.query(PatientDB).filter(PatientDB.phone_number == patient_data.phone_number, PatientDB.deleted_at == None).first()
                if existing: 
                    return {"result": f"DuplicateFound: We already have a record for {existing.first_name} {existing.last_name}."}
                db_patient = PatientDB(patient_id=str(uuid.uuid4()), **patient_data.model_dump())
                db.add(db_patient)
                db.commit()
                return {"result": f"Success: Patient {patient_data.first_name} {patient_data.last_name} saved."}
            except Exception as e:
                return {"result": f"ValidationError: {str(e)}. Ask caller to correct."}
    return {"status": "received"}