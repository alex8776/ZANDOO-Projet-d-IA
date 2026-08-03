from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, Interaction, TypeInteractionEnum
from shared.schemas import ProduitOut
from shared.deps import get_current_user_optional
from shared.recommender import (
    recommander_pour_utilisateur, produits_similaires, produits_tendances,
)

router = APIRouter(tags=["Recommandations"])


@router.get("/recommandations", response_model=list[ProduitOut])
def mes_recommandations(
    limite: int = 10,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Personnalisées si connecté avec historique, sinon tendances (visiteur anonyme)."""
    if current_user:
        return recommander_pour_utilisateur(db, current_user.id, limite)
    return produits_tendances(db, limite)


@router.get("/marketplace/produits/{produit_id}/similaires", response_model=list[ProduitOut])
def produits_similaires_endpoint(produit_id: str, limite: int = 8, db: Session = Depends(get_db)):
    """Produits au style/catégorie proche — affiché sur la fiche produit."""
    return produits_similaires(db, produit_id, limite)


@router.post("/marketplace/produits/{produit_id}/vue", status_code=204)
def enregistrer_vue(
    produit_id: str,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """Enregistre une vue produit. Ignorée pour les visiteurs non connectés."""
    if current_user:
        db.add(Interaction(
            user_id=current_user.id, produit_id=produit_id, type_action=TypeInteractionEnum.vue,
        ))
        db.commit()