from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import (
    User, Boutique, Produit, CommandeItem, Commande,
    Paiement, Retrait, TypePaiementEnum, StatutPaiementEnum, StatutRetraitEnum,
    StatutCommandeEnum,
)
from shared.schemas import ProduitCreate, ProduitUpdate, ProduitOut, RetraitCreate
from shared.deps import require_role
from shared.pawapay import initier_retrait, PawaPayError

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord Vendeur"])


def _ma_boutique(db: Session, vendeur_id: str) -> Boutique:
    boutique = db.query(Boutique).filter(Boutique.vendeur_id == vendeur_id).first()
    if not boutique:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Créez d'abord votre boutique")
    return boutique


# ----------------------------------------------------------------
# Infos vendeur / résumé
# ----------------------------------------------------------------
@router.get("/resume")
def resume(current_user: User = Depends(require_role("vendeur")), db: Session = Depends(get_db)):
    boutique = _ma_boutique(db, current_user.id)
    nb_produits = db.query(Produit).filter(Produit.boutique_id == boutique.id).count()
    nb_ventes = db.query(CommandeItem).filter(CommandeItem.boutique_id == boutique.id).count()

    return {
        "vendeur": {"nom": current_user.nom, "prenom": current_user.prenom, "email": current_user.email},
        "boutique": {"nom": boutique.nom, "statut": boutique.statut.value, "solde": boutique.solde},
        "nb_produits": nb_produits,
        "nb_ventes": nb_ventes,
    }


# ----------------------------------------------------------------
# Gestion des produits (bouton "Ajouter un produit" + liste + édition)
# ----------------------------------------------------------------
@router.post("/produits", response_model=ProduitOut, status_code=status.HTTP_201_CREATED)
def ajouter_produit(
    payload: ProduitCreate,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    boutique = _ma_boutique(db, current_user.id)
    produit = Produit(boutique_id=boutique.id, **payload.model_dump())
    db.add(produit)
    db.commit()
    db.refresh(produit)
    return produit


@router.get("/produits", response_model=list[ProduitOut])
def mes_produits(current_user: User = Depends(require_role("vendeur")), db: Session = Depends(get_db)):
    boutique = _ma_boutique(db, current_user.id)
    return db.query(Produit).filter(Produit.boutique_id == boutique.id).order_by(Produit.created_at.desc()).all()


@router.put("/produits/{produit_id}", response_model=ProduitOut)
def modifier_produit(
    produit_id: str,
    payload: ProduitUpdate,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    boutique = _ma_boutique(db, current_user.id)
    produit = db.query(Produit).filter(Produit.id == produit_id, Produit.boutique_id == boutique.id).first()
    if not produit:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produit introuvable")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(produit, field, value)
    db.commit()
    db.refresh(produit)
    return produit


@router.delete("/produits/{produit_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer_produit(
    produit_id: str,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    boutique = _ma_boutique(db, current_user.id)
    produit = db.query(Produit).filter(Produit.id == produit_id, Produit.boutique_id == boutique.id).first()
    if produit:
        db.delete(produit)
        db.commit()


# ----------------------------------------------------------------
# Historique des ventes
# ----------------------------------------------------------------
@router.get("/ventes")
def historique_ventes(current_user: User = Depends(require_role("vendeur")), db: Session = Depends(get_db)):
    boutique = _ma_boutique(db, current_user.id)
    items = (
        db.query(CommandeItem)
        .join(Commande, Commande.id == CommandeItem.commande_id)
        .filter(CommandeItem.boutique_id == boutique.id, Commande.statut != StatutCommandeEnum.en_attente_paiement)
        .order_by(Commande.created_at.desc())
        .all()
    )
    return [
        {
            "commande_numero": item.commande.numero,
            "produit": item.nom_produit,
            "quantite": item.quantite,
            "prix_unitaire": item.prix_unitaire,
            "total_ligne": item.prix_unitaire * item.quantite,
            "statut_commande": item.commande.statut.value,
            "date": item.commande.created_at,
        }
        for item in items
    ]


# ----------------------------------------------------------------
# Retrait du solde (PawaPay payout)
# ----------------------------------------------------------------
@router.post("/retraits", status_code=status.HTTP_201_CREATED)
async def demander_retrait(
    payload: RetraitCreate,
    current_user: User = Depends(require_role("vendeur")),
    db: Session = Depends(get_db),
):
    boutique = _ma_boutique(db, current_user.id)
    if payload.montant > boutique.solde:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Solde insuffisant pour ce retrait")

    try:
        reponse = await initier_retrait(
            montant=str(payload.montant),
            devise="XAF",
            numero_telephone=payload.numero_telephone,
            correspondant="MTN_MOMO_CMR",
        )
    except PawaPayError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Échec de l'initiation du retrait : {exc}")

    paiement = Paiement(
        type=TypePaiementEnum.retrait,
        montant=payload.montant,
        devise="XAF",
        pawapay_payout_id=reponse.get("payoutId"),
        numero_telephone=payload.numero_telephone,
        statut=StatutPaiementEnum.en_attente,
        raw_response=reponse,
    )
    db.add(paiement)
    db.flush()

    db.add(Retrait(
        boutique_id=boutique.id,
        paiement_id=paiement.id,
        montant=payload.montant,
        statut=StatutRetraitEnum.en_attente,
    ))

    # Le solde est débité tout de suite pour éviter les doubles demandes ;
    # en cas d'échec confirmé par le webhook, il est recrédité.
    boutique.solde -= payload.montant

    db.commit()
    return {"message": "Retrait initié", "payout_id": reponse.get("payoutId")}


@router.get("/retraits")
def historique_retraits(current_user: User = Depends(require_role("vendeur")), db: Session = Depends(get_db)):
    boutique = _ma_boutique(db, current_user.id)
    retraits = db.query(Retrait).filter(Retrait.boutique_id == boutique.id).order_by(Retrait.created_at.desc()).all()
    return [
        {"id": r.id, "montant": r.montant, "statut": r.statut.value, "date": r.created_at}
        for r in retraits
    ]


@router.post("/retraits/pawapay/webhook", include_in_schema=False)
async def pawapay_payout_webhook(payload: dict, db: Session = Depends(get_db)):
    """Callback PawaPay confirmant (ou non) un décaissement vendeur."""
    payout_id = payload.get("payoutId")
    statut_pawapay = payload.get("status")

    paiement = db.query(Paiement).filter(Paiement.pawapay_payout_id == payout_id).first()
    if not paiement:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Paiement introuvable")

    retrait = db.query(Retrait).filter(Retrait.paiement_id == paiement.id).first()

    if statut_pawapay == "COMPLETED":
        paiement.statut = StatutPaiementEnum.reussi
        if retrait:
            retrait.statut = StatutRetraitEnum.traite
    elif statut_pawapay == "FAILED":
        paiement.statut = StatutPaiementEnum.echoue
        if retrait:
            retrait.statut = StatutRetraitEnum.echoue
            # Recréditer le solde de la boutique
            boutique = db.query(Boutique).filter(Boutique.id == retrait.boutique_id).first()
            if boutique:
                boutique.solde += retrait.montant

    paiement.raw_response = payload
    db.commit()
    return {"received": True}
