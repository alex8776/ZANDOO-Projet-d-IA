"""
Moteur de recommandations ZANDO — approche hybride légère :
 - Filtrage basé sur le contenu (TF-IDF sur nom + description + catégorie)
 - Pondération par le comportement utilisateur (vues, ajouts panier, achats)
 - Repli sur la popularité pour les nouveaux utilisateurs (cold start)

Tout est recalculé à la volée depuis MySQL — pas d'infra ML dédiée
nécessaire pour un catalogue de cette taille.
"""
from collections import defaultdict
from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from shared.models import (
    Produit, Categorie, Interaction, Commande, CommandeItem,
    TypeInteractionEnum, StatutProduitEnum,
)

# Poids de chaque action dans le profil utilisateur : un achat compte
# beaucoup plus qu'une simple vue.
POIDS_INTERACTION = {
    TypeInteractionEnum.vue: 1.0,
    TypeInteractionEnum.ajout_panier: 3.0,
    TypeInteractionEnum.achat: 5.0,
}

FENETRE_JOURS = 180  # comportement pris en compte sur les 6 derniers mois


def _corpus_produits(db: Session) -> tuple[list[Produit], list[str]]:
    """Tous les produits publiés + un texte concaténé (nom+catégorie+description) pour le TF-IDF."""
    produits = db.query(Produit).filter(Produit.statut == StatutProduitEnum.publie).all()
    categories = {c.id: c.nom for c in db.query(Categorie).all()}

    textes = []
    for p in produits:
        cat_nom = categories.get(p.categorie_id, "")
        # le nom est répété pour lui donner plus de poids que la description
        textes.append(f"{p.nom} {p.nom} {cat_nom} {p.description or ''}")

    return produits, textes


def _matrice_tfidf(textes: list[str]):
    vectorizer = TfidfVectorizer(max_features=2000)
    return vectorizer.fit_transform(textes)


def produits_similaires(db: Session, produit_id: str, limite: int = 8) -> list[Produit]:
    """Produits dont le contenu ressemble le plus au produit donné (fiche produit)."""
    produits, textes = _corpus_produits(db)
    if len(produits) < 2:
        return []

    index_par_id = {p.id: i for i, p in enumerate(produits)}
    if produit_id not in index_par_id:
        return []

    matrice = _matrice_tfidf(textes)
    idx = index_par_id[produit_id]
    similarites = cosine_similarity(matrice[idx], matrice).flatten()

    classement = sorted(
        ((score, i) for i, score in enumerate(similarites) if i != idx),
        reverse=True,
    )
    return [produits[i] for _, i in classement[:limite]]


def produits_tendances(db: Session, limite: int = 10) -> list[Produit]:
    """Repli 'cold start' : produits les plus vendus récemment, sinon les plus récents."""
    depuis = datetime.utcnow() - timedelta(days=FENETRE_JOURS)

    ventes = (
        db.query(CommandeItem.produit_id, func.sum(CommandeItem.quantite).label("total"))
        .join(Produit, Produit.id == CommandeItem.produit_id)
        .join(Commande, Commande.id == CommandeItem.commande_id)
        .filter(Produit.statut == StatutProduitEnum.publie, Commande.created_at >= depuis)
        .group_by(CommandeItem.produit_id)
        .order_by(func.sum(CommandeItem.quantite).desc())
        .limit(limite)
        .all()
    )

    if ventes:
        ids_ordonnes = [v.produit_id for v in ventes]
        par_id = {p.id: p for p in db.query(Produit).filter(Produit.id.in_(ids_ordonnes)).all()}
        return [par_id[i] for i in ids_ordonnes if i in par_id]

    # Pas encore de ventes en base : on retombe sur les produits les plus récents
    return (
        db.query(Produit)
        .filter(Produit.statut == StatutProduitEnum.publie)
        .order_by(Produit.created_at.desc())
        .limit(limite)
        .all()
    )


def recommander_pour_utilisateur(db: Session, user_id: str, limite: int = 10) -> list[Produit]:
    """
    1. Construit le profil de goût de l'utilisateur = moyenne pondérée des
       vecteurs TF-IDF des produits avec lesquels il a interagi.
    2. Classe tous les produits publiés par similarité à ce profil.
    3. Exclut les produits déjà achetés.
    Retombe sur les tendances si l'utilisateur n'a aucun historique exploitable.
    """
    depuis = datetime.utcnow() - timedelta(days=FENETRE_JOURS)
    interactions = (
        db.query(Interaction)
        .filter(Interaction.user_id == user_id, Interaction.created_at >= depuis)
        .all()
    )
    if not interactions:
        return produits_tendances(db, limite)

    produits, textes = _corpus_produits(db)
    if len(produits) < 2:
        return []

    index_par_id = {p.id: i for i, p in enumerate(produits)}
    matrice = _matrice_tfidf(textes)

    poids_par_produit: dict[str, float] = defaultdict(float)
    for inter in interactions:
        poids_par_produit[inter.produit_id] += POIDS_INTERACTION.get(inter.type_action, 1.0)

    profil = None
    total_poids = 0.0
    for produit_id, poids in poids_par_produit.items():
        idx = index_par_id.get(produit_id)
        if idx is None:
            continue
        vecteur = matrice[idx].multiply(poids)
        profil = vecteur if profil is None else profil + vecteur
        total_poids += poids

    if profil is None or total_poids == 0:
        return produits_tendances(db, limite)

    profil = profil / total_poids
    similarites = cosine_similarity(profil, matrice).flatten()

    deja_achetes = {
        row.produit_id
        for row in db.query(CommandeItem.produit_id)
        .join(Commande, Commande.id == CommandeItem.commande_id)
        .filter(Commande.client_id == user_id)
        .all()
    }

    classement = sorted(
        (
            (score, i) for i, score in enumerate(similarites)
            if produits[i].id not in deja_achetes
        ),
        reverse=True,
    )
    resultats = [produits[i] for _, i in classement[:limite]]
    return resultats or produits_tendances(db, limite)