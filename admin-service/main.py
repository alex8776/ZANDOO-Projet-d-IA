"""
ZANDO — Admin Service
Interface destinée à la gestion globale : tableau de bord, finance, modération.
Lancer avec : uvicorn main:app --reload --port 8003  (depuis admin-service/)
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import settings
from routers import auth, dashboard, finance, moderation

app = FastAPI(
    title="ZANDO — Admin Service",
    description="API d'administration de la marketplace ZANDO",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(finance.router)
app.include_router(moderation.router)


@app.get("/health", tags=["Santé"])
def health_check():
    return {"status": "ok", "service": "admin-service"}
