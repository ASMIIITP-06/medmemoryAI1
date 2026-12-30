from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .core import get_db, hash_password, check_password, make_token
from .models import User, PatientProfile

router = APIRouter(prefix="/api/auth")

class Login(BaseModel):
    email: EmailStr
    password: str

class Signup(Login):
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=6, max_length=72)

def response(u: User):
    return {"token": make_token(u.id),
            "user": {"id": u.id, "name": u.name, "email": u.email, "role": u.role}}

@router.post("/signup")
def signup(body: Signup, db: Session = Depends(get_db)):
    if len(body.password.encode()) > 72:
        raise HTTPException(422, "Password is too long")
    user = User(name=body.name, email=body.email.lower(),
                password_hash=hash_password(body.password), role="patient")
    try:
        db.add(user)
        db.flush()
        db.add(PatientProfile(user_id=user.id))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return response(user)

@router.post("/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not check_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return response(user)
