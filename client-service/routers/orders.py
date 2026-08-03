import random
import string
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from shared.database import get_db
from shared.models import (
    User, Panier, Commande, CommandeItem, Paiement,
    StatutCommandeEnum, TypePaiementEnum, StatutPaiementEnum,
)
from shared.schemas import OrderCreate, CommandeOut
from shared.deps import require_role
from shared.pawapay import initier_depot, PawaPayError

router = APIRouter(prefix="/commandes", tags=["Commandes & Paiement"])


def _generer_numero() -> str:
    suffixe = "".join(random.choices(string.digits, k=6))
    return f"ZND-{datetime.now().year}-{suffixe}"


@router.post("", response_model=CommandeOut, status_code=status.HTTP_201_CREATED)
async def creer_commande(
    payload: OrderCreate,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    """
    Transforme le panier du client en commande, puis initie le paiement
    mobile money via PawaPay. La commande reste `en_attente_paiement`
    jusqu'à confirmation via le webhook /commandes/pawapay/webhook.
    """
    panier = db.query(Panier).filter(Panier.client_id == current_user.id).first()
    if not panier or not panier.items:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Le panier est vide")

    # Vérification du stock + calcul du total
    montant_total = 0
    for item in panier.items:
        if item.produit.stock < item.quantite:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Stock insuffisant pour « {item.produit.nom} »",
            )
        montant_total += item.produit.prix * item.quantite

    commande = Commande(
        numero=_generer_numero(),
        client_id=current_user.id,
        montant_total=montant_total,
        adresse_livraison=payload.adresse_livraison,
        statut=StatutCommandeEnum.en_attente_paiement,
    )
    db.add(commande)
    db.flush()  # récupère commande.id avant de créer les items

    for item in panier.items:
        db.add(CommandeItem(
            commande_id=commande.id,
            produit_id=item.produit_id,
            boutique_id=item.produit.boutique_id,
            nom_produit=item.produit.nom,
            prix_unitaire=item.produit.prix,
            quantite=item.quantite,
        ))
        # On réserve le stock immédiatement pour éviter la survente
        item.produit.stock -= item.quantite

    # Initiation du paiement PawaPay
    try:
        reponse_pawapay = await initier_depot(
            montant=str(montant_total),
            devise="XAF",
            numero_telephone=payload.numero_telephone_paiement,
            correspondant=payload.correspondant,
        )
    except PawaPayError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Échec de l'initiation du paiement : {exc}")

    paiement = Paiement(
        commande_id=commande.id,
        type=TypePaiementEnum.achat,
        montant=montant_total,
        devise="XAF",
        pawapay_deposit_id=reponse_pawapay.get("depositId"),
        numero_telephone=payload.numero_telephone_paiement,
        statut=StatutPaiementEnum.en_attente,
        raw_response=reponse_pawapay,
    )
    db.add(paiement)

    # Vider le panier
    for item in list(panier.items):
        db.delete(item)

    db.commit()
    db.refresh(commande)
    return commande


@router.post("/pawapay/webhook", include_in_schema=False)
async def pawapay_webhook(payload: dict, db: Session = Depends(get_db)):
    """
    Endpoint appelé par PawaPay pour notifier le résultat d'un dépôt.
    Met à jour le statut du paiement + de la commande associée.
    NOTE : en production, vérifier la signature du webhook (voir doc PawaPay)
    avant de faire confiance au contenu du payload.
    """
    deposit_id = payload.get("depositId")
    statut_pawapay = payload.get("status")  # ex: "COMPLETED", "FAILED"

    paiement = db.query(Paiement).filter(Paiement.pawapay_deposit_id == deposit_id).first()
    if not paiement:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Paiement introuvable")

    if statut_pawapay == "COMPLETED":
        paiement.statut = StatutPaiementEnum.reussi
        commande = db.query(Commande).filter(Commande.id == paiement.commande_id).first()
        if commande:
            commande.statut = StatutCommandeEnum.payee
            # Crédite le solde de chaque boutique concernée (moins commission)
            for item in commande.items:
                boutique = item.boutique
                montant_ligne = item.prix_unitaire * item.quantite
                commission = montant_ligne * (boutique.commission_taux / 100)
                boutique.solde += (montant_ligne - commission)
    elif statut_pawapay == "FAILED":
        paiement.statut = StatutPaiementEnum.echoue
        commande = db.query(Commande).filter(Commande.id == paiement.commande_id).first()
        if commande:
            commande.statut = StatutCommandeEnum.annulee
            # Restitution du stock réservé
            for item in commande.items:
                item.produit.stock += item.quantite

    paiement.raw_response = payload
    db.commit()
    return {"received": True}


@router.get("", response_model=list[CommandeOut])
def mes_commandes(current_user: User = Depends(require_role("client")), db: Session = Depends(get_db)):
    return db.query(Commande).filter(Commande.client_id == current_user.id).order_by(Commande.created_at.desc()).all()


@router.get("/{commande_id}", response_model=CommandeOut)
def detail_commande(
    commande_id: str,
    current_user: User = Depends(require_role("client")),
    db: Session = Depends(get_db),
):
    commande = db.query(Commande).filter(
        Commande.id == commande_id, Commande.client_id == current_user.id
    ).first()
    if not commande:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Commande introuvable")
    return commande
