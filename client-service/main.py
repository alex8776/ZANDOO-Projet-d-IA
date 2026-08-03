"""
ZANDO — Client Service
Interface destinée aux acheteurs : compte, profil, marketplace, panier, commandes.
Lancer avec : uvicorn main:app --reload --port 8001  (depuis client-service/)
"""
import sys
from pathlib import Path

# Permet d'importer le package `shared` situé à la racine du projet
sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.config import settings
from routers import auth, profile, marketplace, cart, orders
from routers import auth, profile, marketplace, cart, orders, recommendations

app = FastAPI(
    title="ZANDO — Client Service",
    description="API destinée aux acheteurs de la marketplace ZANDO",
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
app.include_router(profile.router)
app.include_router(marketplace.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(recommendations.router)


@app.get("/health", tags=["Santé"])
def health_check():
    return {"status": "ok", "service": "client-service"}
