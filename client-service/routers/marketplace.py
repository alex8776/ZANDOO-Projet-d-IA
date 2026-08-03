from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import Produit, Categorie, StatutProduitEnum
from shared.schemas import ProduitOut

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    categories = db.query(Categorie).all()
    return [{"id": c.id, "nom": c.nom, "parent_id": c.parent_id} for c in categories]


@router.get("/produits", response_model=list[ProduitOut])
def list_produits(
    q: str | None = Query(None, description="Recherche par mot-clé"),
    categorie_id: int | None = None,
    prix_min: float | None = None,
    prix_max: float | None = None,
    page: int = 1,
    taille: int = Query(20, le=100),
    db: Session = Depends(get_db),
):
    """Navigation marketplace : filtres + recherche plein texte, uniquement les produits publiés."""
    query = db.query(Produit).filter(Produit.statut == StatutProduitEnum.publie)

    if q:
        # Recherche simple (fonctionne partout) ; en prod, préférer
        # MATCH(nom, description) AGAINST (:q) pour tirer parti du FULLTEXT index.
        like = f"%{q}%"
        query = query.filter(Produit.nom.ilike(like))

    if categorie_id:
        query = query.filter(Produit.categorie_id == categorie_id)
    if prix_min is not None:
        query = query.filter(Produit.prix >= prix_min)
    if prix_max is not None:
        query = query.filter(Produit.prix <= prix_max)

    return query.offset((page - 1) * taille).limit(taille).all()


@router.get("/produits/{produit_id}", response_model=ProduitOut)
def get_produit(produit_id: str, db: Session = Depends(get_db)):
    produit = db.query(Produit).filter(
        Produit.id == produit_id, Produit.statut == StatutProduitEnum.publie
    ).first()
    if not produit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    return produit
