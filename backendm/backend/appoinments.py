from datetime import datetime, date, time, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Index, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .core import get_db
from .models import User, DoctorProfile, Appointment, AppointmentMessage, Consent
from .dashboards import patient, any_user, rows, row, now

router = APIRouter(prefix="/api")

active = Appointment.status != "cancelled"
Index("uq_doctor_slot", Appointment.doctor_id, Appointment.slot, unique=True,
      postgresql_where=active, sqlite_where=active)

class Booking(BaseModel):
    doctor_id: int
    slot: datetime
    reason: str = Field("", max_length=1000)
    share_records: bool = False

class Message(BaseModel):
    content: str = Field(min_length=1, max_length=3000)

def free_slots(db, doctor_id, day):
    taken = set(db.scalars(select(Appointment.slot).where(
        Appointment.doctor_id == doctor_id, active)))
    times = [datetime.combine(day, time(h, m)) for h in range(10, 17) for m in (0, 30)]
    return [t for t in times if t > now() and t not in taken]

def mine(db, appointment_id, user):
    a = db.get(Appointment, appointment_id)
    if not a or user.id not in (a.patient_id, a.doctor_id):
        raise HTTPException(404, "Appointment not found")
    return a

@router.get("/doctors")
def doctors(specialty: str = ""):
    with_db = next(get_db())
    query = select(User, DoctorProfile).join(DoctorProfile, DoctorProfile.user_id == User.id)
    if specialty:
        query = query.where(DoctorProfile.specialty.ilike(specialty))
    result = [{"id": u.id, "name": u.name, "specialty": d.specialty,
               "hospital": d.hospital, "fee": d.fee} for u, d in with_db.execute(query)]
    with_db.close()
    return result

@router.get("/doctors/{doctor_id}/slots")
def slots(doctor_id: int, day: date | None = None, db: Session = Depends(get_db)):
    return free_slots(db, doctor_id, day or now().date() + timedelta(days=1))

@router.post("/appointments")
def book(body: Booking, user=Depends(patient), db: Session = Depends(get_db)):
    doc = db.get(User, body.doctor_id)
    if not doc or doc.role != "doctor":
        raise HTTPException(404, "Doctor not found")
    slot = body.slot.replace(tzinfo=None)
    if slot not in free_slots(db, doc.id, slot.date()):
        raise HTTPException(409, "Slot is not available")
    a = Appointment(patient_id=user.id, doctor_id=doc.id, slot=slot, reason=body.reason)
    db.add(a)
    if body.share_records:
        consent = db.scalar(select(Consent).where(
            Consent.patient_id == user.id, Consent.doctor_id == doc.id))
        if consent:
            consent.granted = True
        else:
            db.add(Consent(patient_id=user.id, doctor_id=doc.id, granted=True))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Slot is not available")
    return row(a)

@router.post("/appointments/{appointment_id}/cancel")
def cancel(appointment_id: int, user=Depends(any_user), db: Session = Depends(get_db)):
    a = mine(db, appointment_id, user)
    if a.status != "booked":
        raise HTTPException(400, "Cannot cancel this appointment")
    a.status = "cancelled"
    db.commit()
    return row(a)

@router.get("/appointments/{appointment_id}/messages")
def messages(appointment_id: int, user=Depends(any_user), db: Session = Depends(get_db)):
    mine(db, appointment_id, user)
    return rows(db, AppointmentMessage,
                AppointmentMessage.appointment_id == appointment_id)[::-1]

@router.post("/appointments/{appointment_id}/messages")
def post_message(appointment_id: int, body: Message, user=Depends(any_user),
                 db: Session = Depends(get_db)):
    mine(db, appointment_id, user)
    m = AppointmentMessage(appointment_id=appointment_id, sender_id=user.id,
                           content=body.content)
    db.add(m)
    db.commit()
    return row(m)
