import base64, json
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy import ForeignKey, LargeBinary, select
from sqlalchemy.orm import Session, Mapped, mapped_column
from google.genai import types
from .core import Base, get_db
from .models import Report, ReportValue
from .dashboards import patient, any_user, check_access, rows
from .chat import ask_gemini

router = APIRouter(prefix="/api")

class ReportFile(Base):
    __tablename__ = "report_files"
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)

SIGNATURES = {b"%PDF": "application/pdf", b"\x89PNG": "image/png",
              b"\xff\xd8\xff": "image/jpeg"}

PROMPT = """Read this medical report. Return JSON:
{"summary": "simple language", "values": [{"test": "", "value": "", "unit": ""}]}
Use only what is written. Do not diagnose."""

def trend(db, pid, report, v):
    old = db.scalar(select(ReportValue.value).join(Report, Report.id == ReportValue.report_id)
        .where(Report.patient_id == pid, Report.report_date < report.report_date,
               ReportValue.test.ilike(v.test), ReportValue.unit == v.unit)
        .order_by(Report.report_date.desc()).limit(1))
    try:
        diff = float(v.value) - float(old)
    except (TypeError, ValueError):
        return None
    return "rising" if diff > 0 else "falling" if diff < 0 else "stable"

@router.post("/patient/reports")
def upload(file: UploadFile | None = File(None), text: str = Form(""),
           title: str = Form("Medical report"), report_date: date | None = Form(None),
           user=Depends(patient), db: Session = Depends(get_db)):
    contents, data, mime = [PROMPT], None, None
    if file and file.filename:
        data = file.file.read(4_000_001)
        mime = next((m for s, m in SIGNATURES.items() if data.startswith(s)), None)
        if len(data) > 4_000_000 or not mime:
            raise HTTPException(400, "Upload a PDF, JPG or PNG under 4 MB")
        contents.append(types.Part.from_bytes(data=data, mime_type=mime))
    if text.strip():
        contents.append(text[:20000])
    if len(contents) == 1:
        raise HTTPException(400, "Add a file or report text")
    try:
        result = json.loads(ask_gemini(contents, "Extract facts accurately.", True))
        summary = str(result["summary"])
        values = [ReportValue(test=str(v["test"]), value=str(v["value"]),
                              unit=str(v.get("unit") or "")) for v in result["values"]]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(502, "Could not read the report")

    report = Report(patient_id=user.id, title=title, summary=summary, mime=mime,
                    report_date=report_date or date.today(),
                    filename=file.filename if data else None)
    db.add(report)
    db.flush()
    output = []
    for v in values:
        v.report_id = report.id
        output.append({"test": v.test, "value": v.value, "unit": v.unit,
                       "trend": trend(db, user.id, report, v)})
        db.add(v)
    if data:
        db.add(ReportFile(report_id=report.id, data=data))
    db.commit()
    return {"id": report.id, "title": title, "summary": summary, "values": output}

@router.get("/patient/reports")
def list_reports(user=Depends(patient), db: Session = Depends(get_db)):
    found = rows(db, Report, Report.patient_id == user.id)
    for r in found:
        r["values"] = rows(db, ReportValue, ReportValue.report_id == r["id"])
    return found

@router.delete("/patient/reports/{report_id}")
def remove(report_id: int, user=Depends(patient), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    if not report or report.patient_id != user.id:
        raise HTTPException(404, "Report not found")
    db.delete(report)
    db.commit()
    return {"ok": True}

@router.get("/reports/{report_id}/file")
def get_file(report_id: int, user=Depends(any_user), db: Session = Depends(get_db)):
    report = db.get(Report, report_id)
    stored = db.get(ReportFile, report_id)
    if not report or not stored:
        raise HTTPException(404, "File not found")
    if report.patient_id != user.id:
        check_access(db, user.id, report.patient_id)
    return {"filename": report.filename, "mime": report.mime,
            "data": base64.b64encode(stored.data).decode()}
