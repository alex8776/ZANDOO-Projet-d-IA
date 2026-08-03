"""
Client PawaPay — encapsule les appels à l'API de paiement mobile money.

Documentation officielle : https://docs.pawapay.io
Deux opérations principales :
  - Deposit (dépôt) : le CLIENT paie une commande -> l'argent arrive chez ZANDO
  - Payout (décaissement) : le VENDEUR retire son solde -> ZANDO paie le vendeur

NOTE : les noms exacts des champs peuvent évoluer selon la version de
l'API PawaPay — vérifier la doc au moment de l'intégration réelle et
ajuster ce fichier en conséquence. La structure ci-dessous suit le
schéma standard v2 (deposits/payouts) au moment de l'écriture.
"""
import uuid
import httpx

from shared.config import settings

HEADERS = {
    "Authorization": f"Bearer {settings.PAWAPAY_API_KEY}",
    "Content-Type": "application/json",
}


class PawaPayError(Exception):
    pass


async def initier_depot(montant: str, devise: str, numero_telephone: str, correspondant: str) -> dict:
    """
    Initie un dépôt (le client paie sa commande).
    `correspondant` = l'opérateur mobile money (ex: MTN_MOMO_CMR, ORANGE_CMR...)
    selon la nomenclature PawaPay.
    """
    deposit_id = str(uuid.uuid4())
    payload = {
        "depositId": deposit_id,
        "amount": montant,
        "currency": devise,
        "correspondent": correspondant,
        "payer": {
            "type": "MSISDN",
            "address": {"value": numero_telephone},
        },
    }

    async with httpx.AsyncClient(base_url=settings.PAWAPAY_BASE_URL, headers=HEADERS, timeout=30) as client:
        response = await client.post("/deposits", json=payload)
        if response.status_code >= 400:
            raise PawaPayError(f"Erreur PawaPay (dépôt) : {response.status_code} — {response.text}")
        return response.json()


async def initier_retrait(montant: str, devise: str, numero_telephone: str, correspondant: str) -> dict:
    """Initie un décaissement (le vendeur retire son solde)."""
    payout_id = str(uuid.uuid4())
    payload = {
        "payoutId": payout_id,
        "amount": montant,
        "currency": devise,
        "correspondent": correspondant,
        "recipient": {
            "type": "MSISDN",
            "address": {"value": numero_telephone},
        },
    }

    async with httpx.AsyncClient(base_url=settings.PAWAPAY_BASE_URL, headers=HEADERS, timeout=30) as client:
        response = await client.post("/payouts", json=payload)
        if response.status_code >= 400:
            raise PawaPayError(f"Erreur PawaPay (retrait) : {response.status_code} — {response.text}")
        return response.json()


async def verifier_statut_depot(deposit_id: str) -> dict:
    async with httpx.AsyncClient(base_url=settings.PAWAPAY_BASE_URL, headers=HEADERS, timeout=30) as client:
        response = await client.get(f"/deposits/{deposit_id}")
        if response.status_code >= 400:
            raise PawaPayError(f"Erreur PawaPay (statut dépôt) : {response.status_code} — {response.text}")
        return response.json()


async def verifier_statut_retrait(payout_id: str) -> dict:
    async with httpx.AsyncClient(base_url=settings.PAWAPAY_BASE_URL, headers=HEADERS, timeout=30) as client:
        response = await client.get(f"/payouts/{payout_id}")
        if response.status_code >= 400:
            raise PawaPayError(f"Erreur PawaPay (statut retrait) : {response.status_code} — {response.text}")
        return response.json()
