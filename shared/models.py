"""
Modèles SQLAlchemy — ORM partagé par les 3 microservices ZANDO.

Chaque service (client/vendeur/admin) importe uniquement les modèles
dont il a besoin, mais tous partagent la même base MySQL.
"""
import uuid
import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String, Text, Integer, Numeric, Boolean, DateTime,
    ForeignKey, Enum, JSON, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


# ================================================================
# 1. UTILISATEURS
# ================================================================
class RoleEnum(str, enum.Enum):
    client = "client"
    vendeur = "vendeur"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[RoleEnum] = mapped_column(Enum(RoleEnum), default=RoleEnum.client, nullable=False)

    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    telephone: Mapped[str | None] = mapped_column(String(20))
    adresse: Mapped[str | None] = mapped_column(String(255))
    ville: Mapped[str | None] = mapped_column(String(100))
    pays: Mapped[str | None] = mapped_column(String(100))
    avatar_url: Mapped[str | None] = mapped_column(String(500))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relations
    boutiques: Mapped[list["Boutique"]] = relationship(back_populates="vendeur")
    panier: Mapped["Panier"] = relationship(back_populates="client", uselist=False)
    commandes: Mapped[list["Commande"]] = relationship(back_populates="client")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


# ================================================================
# 2. BOUTIQUES
# ================================================================
class StatutBoutiqueEnum(str, enum.Enum):
    en_attente = "en_attente"
    active = "active"
    suspendue = "suspendue"


class Boutique(Base):
    __tablename__ = "boutiques"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    vendeur_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    nom: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    logo_url: Mapped[str | None] = mapped_column(String(500))
    banniere_url: Mapped[str | None] = mapped_column(String(500))
    adresse: Mapped[str | None] = mapped_column(String(255))
    telephone: Mapped[str | None] = mapped_column(String(20))

    statut: Mapped[StatutBoutiqueEnum] = mapped_column(
        Enum(StatutBoutiqueEnum), default=StatutBoutiqueEnum.en_attente
    )
    solde: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    commission_taux: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=10.00)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    vendeur: Mapped["User"] = relationship(back_populates="boutiques")
    produits: Mapped[list["Produit"]] = relationship(back_populates="boutique")
    retraits: Mapped[list["Retrait"]] = relationship(back_populates="boutique")


# ================================================================
# 3. CATÉGORIES & PRODUITS
# ================================================================
class Categorie(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("categories.id", ondelete="SET NULL"))


class StatutProduitEnum(str, enum.Enum):
    brouillon = "brouillon"
    publie = "publie"
    rupture = "rupture"
    archive = "archive"


class Produit(Base):
    __tablename__ = "produits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    boutique_id: Mapped[str] = mapped_column(String(36), ForeignKey("boutiques.id", ondelete="CASCADE"))
    categorie_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("categories.id", ondelete="SET NULL"))

    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    prix: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    statut: Mapped[StatutProduitEnum] = mapped_column(Enum(StatutProduitEnum), default=StatutProduitEnum.brouillon)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    boutique: Mapped["Boutique"] = relationship(back_populates="produits")
    images: Mapped[list["ProduitImage"]] = relationship(back_populates="produit", cascade="all, delete-orphan")


class ProduitImage(Base):
    __tablename__ = "produit_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    produit_id: Mapped[str] = mapped_column(String(36), ForeignKey("produits.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    ordre: Mapped[int] = mapped_column(Integer, default=0)

    produit: Mapped["Produit"] = relationship(back_populates="images")


# ================================================================
# 4. PANIER
# ================================================================
class Panier(Base):
    __tablename__ = "paniers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    client: Mapped["User"] = relationship(back_populates="panier")
    items: Mapped[list["PanierItem"]] = relationship(back_populates="panier", cascade="all, delete-orphan")


class PanierItem(Base):
    __tablename__ = "panier_items"
    __table_args__ = (UniqueConstraint("panier_id", "produit_id", name="uq_panier_produit"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    panier_id: Mapped[str] = mapped_column(String(36), ForeignKey("paniers.id", ondelete="CASCADE"))
    produit_id: Mapped[str] = mapped_column(String(36), ForeignKey("produits.id", ondelete="CASCADE"))
    quantite: Mapped[int] = mapped_column(Integer, default=1)
    added_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    panier: Mapped["Panier"] = relationship(back_populates="items")
    produit: Mapped["Produit"] = relationship()


# ================================================================
# 5. COMMANDES
# ================================================================
class StatutCommandeEnum(str, enum.Enum):
    en_attente_paiement = "en_attente_paiement"
    payee = "payee"
    en_preparation = "en_preparation"
    expediee = "expediee"
    livree = "livree"
    annulee = "annulee"


class Commande(Base):
    __tablename__ = "commandes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    numero: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    client_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    montant_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    adresse_livraison: Mapped[str] = mapped_column(String(255), nullable=False)
    statut: Mapped[StatutCommandeEnum] = mapped_column(
        Enum(StatutCommandeEnum), default=StatutCommandeEnum.en_attente_paiement
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    client: Mapped["User"] = relationship(back_populates="commandes")
    items: Mapped[list["CommandeItem"]] = relationship(back_populates="commande", cascade="all, delete-orphan")
    paiements: Mapped[list["Paiement"]] = relationship(back_populates="commande")


class CommandeItem(Base):
    __tablename__ = "commande_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    commande_id: Mapped[str] = mapped_column(String(36), ForeignKey("commandes.id", ondelete="CASCADE"))
    produit_id: Mapped[str] = mapped_column(String(36), ForeignKey("produits.id"))
    boutique_id: Mapped[str] = mapped_column(String(36), ForeignKey("boutiques.id"))
    nom_produit: Mapped[str] = mapped_column(String(200), nullable=False)   # snapshot
    prix_unitaire: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)  # snapshot
    quantite: Mapped[int] = mapped_column(Integer, nullable=False)

    commande: Mapped["Commande"] = relationship(back_populates="items")
    boutique: Mapped["Boutique"] = relationship()
    produit: Mapped["Produit"] = relationship()


# ================================================================
# 6. PAIEMENTS & RETRAITS (PawaPay)
# ================================================================
class TypePaiementEnum(str, enum.Enum):
    achat = "achat"
    retrait = "retrait"


class StatutPaiementEnum(str, enum.Enum):
    en_attente = "en_attente"
    accepte = "accepte"
    reussi = "reussi"
    echoue = "echoue"


class Paiement(Base):
    __tablename__ = "paiements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    commande_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("commandes.id"))
    type: Mapped[TypePaiementEnum] = mapped_column(Enum(TypePaiementEnum), nullable=False)
    montant: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    devise: Mapped[str] = mapped_column(String(10), default="XAF")

    pawapay_deposit_id: Mapped[str | None] = mapped_column(String(100))
    pawapay_payout_id: Mapped[str | None] = mapped_column(String(100))
    numero_telephone: Mapped[str | None] = mapped_column(String(20))

    statut: Mapped[StatutPaiementEnum] = mapped_column(Enum(StatutPaiementEnum), default=StatutPaiementEnum.en_attente)
    raw_response: Mapped[dict | None] = mapped_column(JSON)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    commande: Mapped["Commande"] = relationship(back_populates="paiements")


class StatutRetraitEnum(str, enum.Enum):
    en_attente = "en_attente"
    traite = "traite"
    echoue = "echoue"


class Retrait(Base):
    __tablename__ = "retraits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    boutique_id: Mapped[str] = mapped_column(String(36), ForeignKey("boutiques.id", ondelete="CASCADE"))
    paiement_id: Mapped[str] = mapped_column(String(36), ForeignKey("paiements.id"))
    montant: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    statut: Mapped[StatutRetraitEnum] = mapped_column(Enum(StatutRetraitEnum), default=StatutRetraitEnum.en_attente)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    boutique: Mapped["Boutique"] = relationship(back_populates="retraits")


# ================================================================
# 7. CONFIGURATION PLATEFORME
# ================================================================
class PlatformConfig(Base):
    __tablename__ = "platform_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    commission_taux_defaut: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=10.00)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class TypeInteractionEnum(str, enum.Enum):
    vue = "vue"
    ajout_panier = "ajout_panier"
    achat = "achat"


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    produit_id: Mapped[str] = mapped_column(String(36), ForeignKey("produits.id", ondelete="CASCADE"))
    type_action: Mapped[TypeInteractionEnum] = mapped_column(Enum(TypeInteractionEnum), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship()
    produit: Mapped["Produit"] = relationship()