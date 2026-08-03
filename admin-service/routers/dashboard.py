from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, RoleEnum, Boutique, Produit, Commande
from shared.deps import require_role

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord Admin"])


@router.get("/resume")
def resume_global(current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    """Compteurs globaux affichés en haut du tableau de bord admin."""
    return {
        "nb_vendeurs": db.query(Boutique).count(),
        "nb_clients": db.query(User).filter(User.role == RoleEnum.client).count(),
        "nb_produits": db.query(Produit).count(),
        "nb_commandes": db.query(Commande).count(),
    }


@router.get("/vendeurs")
def liste_vendeurs(current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    boutiques = db.query(Boutique).all()
    return [
        {
            "id": b.id,
            "nom_boutique": b.nom,
            "vendeur": f"{b.vendeur.prenom} {b.vendeur.nom}",
            "email": b.vendeur.email,
            "statut": b.statut.value,
            "solde": b.solde,
            "nb_produits": len(b.produits),
            "created_at": b.created_at,
        }
        for b in boutiques
    ]


@router.get("/clients")
def liste_clients(current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    clients = db.query(User).filter(User.role == RoleEnum.client).all()
    return [
        {"id": c.id, "nom": f"{c.prenom} {c.nom}", "email": c.email, "created_at": c.created_at}
        for c in clients
    ]
