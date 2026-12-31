from datetime import date, datetime
from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from .core import Base

def fk(target, **kw):
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), index=True, **kw)

class Row:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

class User(Row, Base):
    __tablename__ = "users"
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10), default="patient")

class PatientProfile(Row, Base):
    __tablename__ = "patient_profiles"
    user_id: Mapped[int] = fk("users.id", unique=True)
    age: Mapped[int | None]
    gender: Mapped[str | None]
    blood_group: Mapped[str | None]
    height: Mapped[float | None]
    weight: Mapped[float | None]
    phone: Mapped[str | None]
    emergency_contact: Mapped[str | None]

class DoctorProfile(Row, Base):
    __tablename__ = "doctor_profiles"
    user_id: Mapped[int] = fk("users.id", unique=True)
    specialty: Mapped[str] = mapped_column(index=True)
    hospital: Mapped[str | None]
    fee: Mapped[int | None]

class MedicalHistory(Row, Base):
    __tablename__ = "medical_history"
    patient_id: Mapped[int] = fk("users.id")
    type: Mapped[str]  # illness, injury, surgery
    name: Mapped[str]
    date: Mapped[str | None]
    notes: Mapped[str | None] = mapped_column(Text)

class Allergy(Row, Base):
    __tablename__ = "allergies"
    patient_id: Mapped[int] = fk("users.id")
    allergen: Mapped[str]
    severity: Mapped[str | None]

class Medication(Row, Base):
    __tablename__ = "medications"
    patient_id: Mapped[int] = fk("users.id")
    name: Mapped[str]
    dosage: Mapped[str | None]

class Symptom(Row, Base):
    __tablename__ = "symptoms"
    patient_id: Mapped[int] = fk("users.id")
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str | None]

class Report(Row, Base):
    __tablename__ = "reports"
    patient_id: Mapped[int] = fk("users.id")
    title: Mapped[str]
    report_date: Mapped[date | None]
    filename: Mapped[str | None]
    mime: Mapped[str | None]
    blob_url: Mapped[str | None]
    summary: Mapped[str | None] = mapped_column(Text)

class ReportValue(Row, Base):
    __tablename__ = "report_values"
    report_id: Mapped[int] = fk("reports.id")
    test: Mapped[str]
    value: Mapped[str]
    unit: Mapped[str | None]

class Appointment(Row, Base):
    __tablename__ = "appointments"
    patient_id: Mapped[int] = fk("users.id")
    doctor_id: Mapped[int] = fk("users.id")
    slot: Mapped[datetime]
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(default="booked")

class Consultation(Row, Base):
    __tablename__ = "consultations"
    appointment_id: Mapped[int] = fk("appointments.id", unique=True)
    notes: Mapped[str | None] = mapped_column(Text)
    diagnosis: Mapped[str | None] = mapped_column(Text)
    prescription: Mapped[str | None] = mapped_column(Text)
    follow_up_date: Mapped[date | None]
    ai_summary: Mapped[str | None] = mapped_column(Text)

class AppointmentMessage(Row, Base):
    __tablename__ = "appointment_messages"
    appointment_id: Mapped[int] = fk("appointments.id")
    sender_id: Mapped[int] = fk("users.id")
    content: Mapped[str] = mapped_column(Text)

class ChatMessage(Row, Base):
    __tablename__ = "chat_messages"
    patient_id: Mapped[int] = fk("users.id")
    role: Mapped[str]
    content: Mapped[str] = mapped_column(Text)

class Notification(Row, Base):
    __tablename__ = "notifications"
    doctor_id: Mapped[int] = fk("users.id")
    patient_id: Mapped[int] = fk("users.id")
    message: Mapped[str] = mapped_column(Text)
    dedupe_key: Mapped[str] = mapped_column(unique=True)
    handled: Mapped[bool] = mapped_column(default=False)

class Consent(Row, Base):
    __tablename__ = "consents"
    patient_id: Mapped[int] = fk("users.id")
    doctor_id: Mapped[int] = fk("users.id")
    granted: Mapped[bool] = mapped_column(default=False)
