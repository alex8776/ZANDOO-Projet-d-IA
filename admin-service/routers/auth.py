from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, RoleEnum, RefreshToken
from shared.schemas import LoginRequest, TokenResponse, UserOut
from shared.security import verify_password, create_access_token, create_refresh_token, hash_token
from shared.deps import get_current_user
from shared.config import settings

router = APIRouter(prefix="/auth", tags=["Authentification Admin"])

# NOTE : volontairement PAS de route /register ici. Un compte admin ne
# doit jamais pouvoir être créé depuis une API publique — il est créé
# via le script `database/seed_admin.py` (voir plus bas) exécuté
# manuellement par l'équipe technique.


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email, User.role == RoleEnum.admin).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Email ou mot de passe incorrect")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Compte désactivé")

    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id)

    db.add(RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    ))
    db.commit()

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
