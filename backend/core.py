import os
from datetime import datetime, timedelta, timezone
import bcrypt, jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session
from sqlalchemy.pool import NullPool

load_dotenv()
url = os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)
SECRET = os.environ["JWT_SECRET"]
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES") or 720)

args = {"prepare_threshold": None} if url.startswith("postgresql") else {}
engine = create_engine(url, poolclass=NullPool, connect_args=args)

class Base(DeclarativeBase):
    pass

def get_db():
    with Session(engine) as db:
        yield db

def hash_password(p: str) -> str:
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt()).decode()

def check_password(p: str, h: str) -> bool:
    return len(p.encode()) <= 72 and bcrypt.checkpw(p.encode(), h.encode())

def make_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET, algorithm=ALGORITHM)

bearer = HTTPBearer(auto_error=False)

def require_role(role: str):
    def dependency(cred: HTTPAuthorizationCredentials = Depends(bearer),
                   db: Session = Depends(get_db)):
        from .models import User
        try:
            data = jwt.decode(cred.credentials, SECRET, algorithms=[ALGORITHM])
            user = db.get(User, int(data["sub"]))
        except (AttributeError, KeyError, ValueError, jwt.PyJWTError):
            user = None
        if not user:
            raise HTTPException(401, "Please log in again")
        if user.role != role:
            raise HTTPException(403, "Not allowed")
        return user
    return dependency
