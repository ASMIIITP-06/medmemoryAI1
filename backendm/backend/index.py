from fastapi import FastAPI
from backend import auth, dashboards, chat, reports, appointments

app = FastAPI(title="MedMemory AI")
for module in (auth, dashboards, chat, reports, appointments):
    app.include_router(module.router)
