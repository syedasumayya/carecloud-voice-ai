# CareCloud Voice AI Agent

## Live Endpoints
* **Phone Number:** [INSERT YOUR VAPI PHONE NUMBER HERE]
* **API Base URL:** [INSERT YOUR NGROK URL HERE]

## Architecture
1. **Telephony & Voice LLM (Vapi.ai):** Manages phone number, STT/TTS, and GPT-4o-mini.
2. **Backend API (FastAPI):** Python REST API with Pydantic validation.
3. **Database (SQLite):** Persistent DB using SQLAlchemy ORM.

## Tech Stack Justification
* **Vapi:** Abstracts WebRTC/WebSocket complexity, saving hours of dev time.
* **Pydantic:** Enforces strict regex validation (DOB, Phone, ZIP) on the server side before DB insertion.
* **Ngrok:** Instant secure tunnel for live review without cloud deploy delays.

## Setup
1. `pip install -r requirements.txt`
2. `uvicorn main:app --reload`
3. Seed data auto-inserts on startup.

## Edge Cases
* Invalid data (future DOB, 3-digit phone) triggers a Pydantic error that the LLM reads to the user for correction.
* Duplicate phone numbers trigger a graceful "already registered" message.
* Soft deletes used (`deleted_at` timestamp).
