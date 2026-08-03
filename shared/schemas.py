"""
Schémas Pydantic — validation des entrées/sorties API.
Partagés par les 3 microservices pour éviter la duplication.
"""
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field


# ================================================================
# AUTH
# ================================================================
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    nom: str
    prenom: str
    telephone: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# ================================================================
# UTILISATEUR
# ================================================================
class UserOut(BaseModel):
    id: str
    email: EmailStr
    role: str
    nom: str
    prenom: str
    telephone: str | None = None
    adresse: str | None = None
    ville: str | None = None
    pays: str | None = None
    avatar_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    nom: str | None = None
    prenom: str | None = None
    telephone: str | None = None
    adresse: str | None = None
    ville: str | None = None
    pays: str | None = None
    avatar_url: str | None = None


# ================================================================
# BOUTIQUE
# ================================================================
class BoutiqueCreate(BaseModel):
    nom: str
    description: str | None = None
    adresse: str | None = None
    telephone: str | None = None


class BoutiqueUpdate(BaseModel):
    nom: str | None = None
    description: str | None = None
    logo_url: str | None = None
    banniere_url: str | None = None
    adresse: str | None = None
    telephone: str | None = None


class BoutiqueOut(BaseModel):
    id: str
    vendeur_id: str
    nom: str
    description: str | None
    logo_url: str | None
    banniere_url: str | None
    statut: str
    solde: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


# ================================================================
# PRODUIT
# ================================================================
class ProduitCreate(BaseModel):
    nom: str
    description: str | None = None
    prix: Decimal = Field(gt=0)
    stock: int = Field(ge=0)
    categorie_id: int | None = None


class ProduitUpdate(BaseModel):
    nom: str | None = None
    description: str | None = None
    prix: Decimal | None = None
    stock: int | None = None
    categorie_id: int | None = None
    statut: str | None = None


class ProduitOut(BaseModel):
    id: str
    boutique_id: str
    categorie_id: int | None
    nom: str
    description: str | None
    prix: Decimal
    stock: int
    statut: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ================================================================
# PANIER
# ================================================================
class PanierItemCreate(BaseModel):
    produit_id: str
    quantite: int = Field(gt=0, default=1)


class PanierItemUpdate(BaseModel):
    quantite: int = Field(gt=0)


class PanierItemOut(BaseModel):
    id: int
    produit_id: str
    quantite: int

    model_config = {"from_attributes": True}


# ================================================================
# COMMANDES
# ================================================================
class OrderCreate(BaseModel):
    adresse_livraison: str
    numero_telephone_paiement: str  # numéro mobile money pour PawaPay
    correspondant: str = "MTN_MOMO_CMR"  # opérateur mobile money (voir doc PawaPay)


class CommandeOut(BaseModel):
    id: str
    numero: str
    montant_total: Decimal
    statut: str
    adresse_livraison: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ================================================================
# RETRAIT (vendeur)
# ================================================================
class RetraitCreate(BaseModel):
    montant: Decimal = Field(gt=0)
    numero_telephone: str
