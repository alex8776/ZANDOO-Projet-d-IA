from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User
from shared.schemas import UserOut, UserUpdate
from shared.deps import require_role

router = APIRouter(prefix="/profile", tags=["Profil Client"])


@router.get("", response_model=UserOut)
def get_profile(current_user: User = Depends(require_role("client"))):
    return current_user


@router.put("", response_model=UserOut)
def update_profile(
    payload: UserUpdate,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user
