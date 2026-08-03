from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, Boutique, Produit, StatutBoutiqueEnum, StatutProduitEnum
from shared.deps import require_role

router = APIRouter(prefix="/moderation", tags=["Modération"])


@router.put("/boutiques/{boutique_id}/activer")
def activer_boutique(
    boutique_id: str,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    boutique = db.query(Boutique).filter(Boutique.id == boutique_id).first()
    if not boutique:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Boutique introuvable")
    boutique.statut = StatutBoutiqueEnum.active
    db.commit()
    return {"message": f"Boutique « {boutique.nom} » activée"}


@router.put("/boutiques/{boutique_id}/suspendre")
def suspendre_boutique(
    boutique_id: str,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    boutique = db.query(Boutique).filter(Boutique.id == boutique_id).first()
    if not boutique:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Boutique introuvable")
    boutique.statut = StatutBoutiqueEnum.suspendue
    db.commit()
    return {"message": f"Boutique « {boutique.nom} » suspendue"}


@router.get("/produits")
def produits_a_moderer(current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    """Liste tous les produits, utile pour repérer ceux à vérifier/archiver."""
    produits = db.query(Produit).order_by(Produit.created_at.desc()).all()
    return [
        {"id": p.id, "nom": p.nom, "boutique": p.boutique.nom, "statut": p.statut.value, "prix": p.prix}
        for p in produits
    ]


@router.put("/produits/{produit_id}/archiver")
def archiver_produit(
    produit_id: str,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    produit = db.query(Produit).filter(Produit.id == produit_id).first()
    if not produit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    produit.statut = StatutProduitEnum.archive
    db.commit()
    return {"message": f"Produit « {produit.nom} » archivé"}
