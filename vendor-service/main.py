"""
ZANDO — Vendor Service
Interface destinée aux commerçants : boutique, produits, ventes, retraits.
Lancer avec : uvicorn main:app --reload --port 8002  (depuis vendor-service/)
"""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import settings
from routers import auth, shop, dashboard

app = FastAPI(
    title="ZANDO — Vendor Service",
    description="API destinée aux vendeurs de la marketplace ZANDO",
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
app.include_router(shop.router)
app.include_router(dashboard.router)


@app.get("/health", tags=["Santé"])
def health_check():
    return {"status": "ok", "service": "vendor-service"}
