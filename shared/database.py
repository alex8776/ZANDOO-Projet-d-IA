"""
Configuration de la base de données — partagée par client-service,
vendor-service et admin-service.

Chaque microservice importe ce module pour obtenir une session DB,
tous pointent vers la même base MySQL `zando`.
"""
import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

# --- Connexion --------------------------------------------------
# Format: mysql+pymysql://<user>:<password>@<host>:<port>/<db>
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:Mickey2.1@localhost:3306/zando",
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # évite les erreurs "MySQL server has gone away"
    pool_recycle=3600,
    echo=False,           # passer à True pour debug SQL
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Classe de base commune à tous les modèles ORM."""
    pass


def get_db() -> Generator:
    """
    Dépendance FastAPI : `db: Session = Depends(get_db)`.
    Garantit la fermeture de la session même en cas d'exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
