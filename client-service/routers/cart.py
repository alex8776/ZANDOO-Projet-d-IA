from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, Panier, PanierItem, Produit
from shared.schemas import PanierItemCreate, PanierItemUpdate
from shared.deps import require_role
from shared.models import User, Panier, PanierItem, Produit, Interaction, TypeInteractionEnum

router = APIRouter(prefix="/panier", tags=["Panier"])


def _get_or_create_panier(db: Session, client_id: str) -> Panier:
    panier = db.query(Panier).filter(Panier.client_id == client_id).first()
    if not panier:
        panier = Panier(client_id=client_id)
        db.add(panier)
        db.commit()
        db.refresh(panier)
    return panier


@router.get("")
def get_panier(current_user: User = Depends(require_role("client")), db: Session = Depends(get_db)):
    panier = _get_or_create_panier(db, current_user.id)
    total = sum(item.produit.prix * item.quantite for item in panier.items)
    return {
        "id": panier.id,
        "items": [
            {
                "id": item.id,
                "produit_id": item.produit_id,
                "nom": item.produit.nom,
                "prix_unitaire": item.produit.prix,
                "quantite": item.quantite,
                "sous_total": item.produit.prix * item.quantite,
            }
            for item in panier.items
        ],
        "total": total,
    }


@router.post("/items", status_code=status.HTTP_201_CREATED)
def add_item(
    payload: PanierItemCreate,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    produit = db.query(Produit).filter(Produit.id == payload.produit_id).first()
    if not produit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")
    if produit.stock < payload.quantite:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Stock insuffisant")

    panier = _get_or_create_panier(db, current_user.id)
    item = db.query(PanierItem).filter(
        PanierItem.panier_id == panier.id, PanierItem.produit_id == payload.produit_id
    ).first()

    if item:
        item.quantite += payload.quantite
    else:
        item = PanierItem(panier_id=panier.id, produit_id=payload.produit_id, quantite=payload.quantite)
        db.add(item)

    db.commit()
    return {"message": "Produit ajouté au panier"}

    db.add(Interaction(
        user_id=current_user.id, produit_id=payload.produit_id, type_action=TypeInteractionEnum.ajout_panier,
    ))
    db.commit()


@router.put("/items/{item_id}")
def update_item(
    item_id: int,
    payload: PanierItemUpdate,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    panier = _get_or_create_panier(db, current_user.id)
    item = db.query(PanierItem).filter(PanierItem.id == item_id, PanierItem.panier_id == panier.id).first()
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Article introuvable dans le panier")

    item.quantite = payload.quantite
    db.commit()
    return {"message": "Quantité mise à jour"}


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_item(
    item_id: int,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    panier = _get_or_create_panier(db, current_user.id)
    item = db.query(PanierItem).filter(PanierItem.id == item_id, PanierItem.panier_id == panier.id).first()
    if item:
        db.delete(item)
        db.commit()
