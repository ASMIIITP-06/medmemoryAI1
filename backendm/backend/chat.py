import os, json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from google import genai
from google.genai import types
from .core import get_db
from .models import ChatMessage
from .dashboards import patient, health_record, rows

router = APIRouter(prefix="/api/patient/chat")

RULES = """You are a cautious health information assistant. Reply in the user's language
(English, Hindi or Hinglish). Check the record for injuries, allergies, conditions and
medicines before suggesting anything, and avoid whatever could conflict with them.
Never give a confirmed diagnosis, prescribe medicine or change treatment. Never invent
history or values. Ask follow-up questions if information is missing, and recommend
a doctor when appropriate."""

RED_FLAGS = ["chest pain", "can't breathe", "cannot breathe", "difficulty breathing",
             "stroke", "unconscious", "severe bleeding", "suicid", "seene me dard",
             "saans nahi", "सीने में दर्द", "सांस नहीं"]

URGENT = ("This may be an emergency. Call 112 or go to the nearest hospital now. "
          "Yeh emergency ho sakti hai, turant 112 par call karein.")

def ask_gemini(contents, system, as_json=False):
    try:
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json" if as_json else "text/plain")
        text = client.models.generate_content(
            model=os.environ["GEMINI_MODEL"], contents=contents, config=config).text
        if not text:
            raise ValueError("Empty reply")
        return text
    except Exception as e:
        print("Gemini error:", type(e).__name__)
        raise HTTPException(502, "AI service is unavailable")

class Question(BaseModel):
    message: str = Field(min_length=1, max_length=3000)

@router.get("")
def history(user=Depends(patient), db: Session = Depends(get_db)):
    return rows(db, ChatMessage, ChatMessage.patient_id == user.id)[::-1]

@router.post("")
def send(body: Question, user=Depends(patient), db: Session = Depends(get_db)):
    urgent = any(w in body.message.lower() for w in RED_FLAGS)
    if urgent:
        reply = URGENT
    else:
        past = history(user, db)[-10:]
        prompt = json.dumps({"record": health_record(db, user.id),
                             "conversation": [[m["role"], m["content"]] for m in past],
                             "question": body.message}, default=str)
        reply = ask_gemini(prompt, RULES)
    db.add(ChatMessage(patient_id=user.id, role="user", content=body.message))
    db.add(ChatMessage(patient_id=user.id, role="assistant", content=reply))
    db.commit()
    return {"reply": reply, "urgent": urgent}

@router.delete("")
def clear(user=Depends(patient), db: Session = Depends(get_db)):
    db.execute(delete(ChatMessage).where(ChatMessage.patient_id == user.id))
    db.commit()
    return {"ok": True}
