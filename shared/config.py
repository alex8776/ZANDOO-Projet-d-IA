"""
Configuration centralisée, partagée par les 3 microservices.
Toutes les valeurs sensibles viennent de variables d'environnement
(voir .env.example à la racine) — ne jamais coder de secrets en dur.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # --- Base de données ---
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://zando_user:changeme@localhost:3306/zando_db",
    )

    # --- JWT ---
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "CHANGE_ME_IN_PRODUCTION")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    # --- PawaPay ---
    PAWAPAY_API_KEY: str = os.getenv("PAWAPAY_API_KEY", "")
    PAWAPAY_BASE_URL: str = os.getenv("PAWAPAY_BASE_URL", "https://api.sandbox.pawapay.io")

    # --- CORS (adresses des frontends autorisées) ---
    ALLOWED_ORIGINS: list[str] = os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")


settings = Settings()
