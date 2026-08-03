from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, Boutique
from shared.schemas import BoutiqueCreate, BoutiqueUpdate, BoutiqueOut
from shared.deps import require_role

router = APIRouter(prefix="/boutique", tags=["Boutique"])


def _ma_boutique(db: Session, vendeur_id: str) -> Boutique:
    boutique = db.query(Boutique).filter(Boutique.vendeur_id == vendeur_id).first()
    if not boutique:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aucune boutique associée à ce compte. Créez-la d'abord.")
    return boutique


@router.post("", response_model=BoutiqueOut, status_code=status.HTTP_201_CREATED)
def creer_boutique(
    payload: BoutiqueCreate,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    if db.query(Boutique).filter(Boutique.vendeur_id == current_user.id).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Vous avez déjà une boutique")

    boutique = Boutique(vendeur_id=current_user.id, **payload.model_dump())
    db.add(boutique)
    db.commit()
    db.refresh(boutique)
    return boutique


@router.get("", response_model=BoutiqueOut)
def ma_boutique(current_user: User = Depends(require_role("vendeur")), db: Session = Depends(get_db)):
    return _ma_boutique(db, current_user.id)


@router.put("", response_model=BoutiqueOut)
def configurer_boutique(
    payload: BoutiqueUpdate,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    boutique = _ma_boutique(db, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(boutique, field, value)
    db.commit()
    db.refresh(boutique)
    return boutique
