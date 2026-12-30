from fastapi import FastAPI
from backend.auth import router as auth_router

app = FastAPI(title="MedMemory AI")
app.include_router(auth_router)

@app.get("/api/health")
def health():
    return {"status": "ok"}
