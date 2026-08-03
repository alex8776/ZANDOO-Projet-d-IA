"""
Dépendances FastAPI communes aux 3 microservices :
- get_current_user : décode le JWT et charge l'utilisateur
- require_role(...) : restreint un endpoint à un ou plusieurs rôles

Chaque service importe ces dépendances plutôt que de réimplémenter
sa propre logique d'auth — c'est ce qui fait qu'un seul login sert
pour les 3 interfaces.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User
from shared.security import decode_token

# tokenUrl est indicatif (pour la doc Swagger) ; l'endpoint réel de login
# se trouve dans le routeur `auth` de chaque service.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiants invalides ou expirés",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception

    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception

    return user


def require_role(*allowed_roles: str):
    """
    Usage : `Depends(require_role("vendeur"))` ou `Depends(require_role("admin"))`.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.value not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Accès refusé : rôle insuffisant pour cette action",
            )
        return current_user

    return role_checker


def get_current_user_optional(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Comme get_current_user, mais retourne None au lieu de lever une 401 si non connecté."""
    if token is None:
        return None
    try:
        return get_current_user(token, db)
    except HTTPException:
        return None