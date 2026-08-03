"""
Sécurité : hachage des mots de passe + émission/validation des JWT.

- Hachage : bcrypt via passlib. bcrypt génère et intègre lui-même un
  sel aléatoire différent à chaque hachage (pas besoin d'une colonne
  `salt` séparée) — c'est le standard recommandé, plus sûr qu'un
  SHA-256 + sel manuel.
- JWT : signé avec HS256, contient le user_id (sub) et le rôle,
  utilisé par les 3 microservices pour valider les requêtes.
"""
import hashlib
from datetime import datetime, timedelta, timezone

from jose import jwt, JWTError
from passlib.context import CryptContext

from shared.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ------------------------------------------------------------------
# Mots de passe
# ------------------------------------------------------------------
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# ------------------------------------------------------------------
# JWT — access token (courte durée, envoyé à chaque requête API)
# ------------------------------------------------------------------
def create_access_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": user_id, "role": role, "type": "access", "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": user_id, "type": "refresh", "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def hash_token(token: str) -> str:
    """Hash utilisé pour stocker le refresh token en base (jamais en clair)."""
    return hashlib.sha256(token.encode()).hexdigest()
