from datetime import datetime, timedelta, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .core import get_db, require_role, bearer, SECRET, ALGORITHM
from .models import *

router = APIRouter(prefix="/api")
patient = require_role("patient")
doctor = require_role("doctor")

def now():  # India time
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)

def row(o):
    return {c.name: getattr(o, c.name) for c in o.__table__.columns}

def rows(db, model, *where):
    return [row(x) for x in db.scalars(select(model).where(*where).order_by(model.id.desc()))]

def any_user(cred=Depends(bearer), db: Session = Depends(get_db)):
    try:
        uid = int(jwt.decode(cred.credentials, SECRET, algorithms=[ALGORITHM])["sub"])
        user = db.get(User, uid)
    except (AttributeError, KeyError, ValueError, jwt.PyJWTError):
        user = None
    if not user:
        raise HTTPException(401, "Please log in again")
    return user

def check_access(db, doctor_id, patient_id):
    ok = db.scalar(select(Consent.id).where(Consent.doctor_id == doctor_id,
                   Consent.patient_id == patient_id, Consent.granted.is_(True)))
    if not ok:
        raise HTTPException(403, "Patient has not shared records")

def health_record(db, pid):
    data = {m.__tablename__: rows(db, m, m.patient_id == pid)
            for m in (MedicalHistory, Allergy, Medication, Symptom, Report)}
    data["profile"] = rows(db, PatientProfile, PatientProfile.user_id == pid)
    data["report_values"] = rows(db, ReportValue, ReportValue.report_id.in_(
        select(Report.id).where(Report.patient_id == pid)))
    return data

@router.get("/patient/overview")
def overview(user=Depends(patient), db: Session = Depends(get_db)):
    return {**health_record(db, user.id),
            "appointments": rows(db, Appointment, Appointment.patient_id == user.id)}

@router.get("/doctor/appointments")
def doctor_appointments(user=Depends(doctor), db: Session = Depends(get_db)):
    found = rows(db, Appointment, Appointment.doctor_id == user.id)
    for a in found:
        a["patient_name"] = db.get(User, a["patient_id"]).name
    return found

@router.get("/doctor/patients")
def doctor_patients(search: str = "", user=Depends(doctor), db: Session = Depends(get_db)):
    query = select(User).join(Consent, Consent.patient_id == User.id).where(
        Consent.doctor_id == user.id, Consent.granted.is_(True),
        User.name.icontains(search, autoescape=True)).distinct()
    return [{"id": p.id, "name": p.name, "email": p.email} for p in db.scalars(query)]

@router.get("/doctor/dashboard")
def doctor_dashboard(user=Depends(doctor), db: Session = Depends(get_db)):
    appts = doctor_appointments(user, db)
    today = now().date()
    return {"today": [a for a in appts if a["slot"].date() == today and a["status"] != "cancelled"],
            "appointments": appts,
            "patients": doctor_patients("", user, db)}

@router.get("/doctor/patients/{patient_id}")
def patient_detail(patient_id: int, user=Depends(doctor), db: Session = Depends(get_db)):
    check_access(db, user.id, patient_id)
    p = db.get(User, patient_id)
    return {"patient": {"id": p.id, "name": p.name, "email": p.email},
            **health_record(db, patient_id)}
