from datetime import datetime, date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import User, Commande, CommandeItem, Boutique, StatutCommandeEnum
from shared.deps import require_role

router = APIRouter(prefix="/finance", tags=["Suivi Financier Admin"])

# Statuts considérés comme "commande payée" pour le calcul du GMV
STATUTS_PAYES = [
    StatutCommandeEnum.payee,
    StatutCommandeEnum.en_preparation,
    StatutCommandeEnum.expediee,
    StatutCommandeEnum.livree,
]


@router.get("/gmv")
def calculer_gmv(
    date_debut: date | None = Query(None),
    date_fin: date | None = Query(None),
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """
    GMV (Gross Merchandise Value) = somme des montants de toutes les
    commandes effectivement payées sur la période, tous vendeurs confondus.
    """
    query = db.query(func.coalesce(func.sum(Commande.montant_total), 0)).filter(
        Commande.statut.in_(STATUTS_PAYES)
    )
    if date_debut:
        query = query.filter(Commande.created_at >= date_debut)
    if date_fin:
        query = query.filter(Commande.created_at <= date_fin)

    gmv = query.scalar()
    return {"gmv": gmv, "devise": "XAF", "periode": {"debut": date_debut, "fin": date_fin}}


@router.get("/benefice")
def calculer_benefice(
    date_debut: date | None = Query(None),
    date_fin: date | None = Query(None),
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """
    Bénéfice de la plateforme = somme des commissions prélevées sur
    chaque ligne de commande payée (commission_taux de chaque boutique).
    """
    query = (
        db.query(CommandeItem, Boutique.commission_taux)
        .join(Commande, Commande.id == CommandeItem.commande_id)
        .join(Boutique, Boutique.id == CommandeItem.boutique_id)
        .filter(Commande.statut.in_(STATUTS_PAYES))
    )
    if date_debut:
        query = query.filter(Commande.created_at >= date_debut)
    if date_fin:
        query = query.filter(Commande.created_at <= date_fin)

    benefice_total = 0
    for item, taux in query.all():
        montant_ligne = item.prix_unitaire * item.quantite
        benefice_total += montant_ligne * (taux / 100)

    return {"benefice": benefice_total, "devise": "XAF", "periode": {"debut": date_debut, "fin": date_fin}}


@router.get("/resume-financier")
def resume_financier(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    """Vue combinée GMV + bénéfice, pratique pour un widget unique du dashboard."""
    gmv_data = calculer_gmv(current_user=current_user, db=db)
    benefice_data = calculer_benefice(current_user=current_user, db=db)
    return {"gmv": gmv_data["gmv"], "benefice": benefice_data["benefice"], "devise": "XAF"}
