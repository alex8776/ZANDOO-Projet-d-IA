from sqlalchemy.orm import Session
from app import models
from app.models import Product

# Ajouter un seul produit
def create_product(db: Session, product):
    db_product = models.Product(**product.dict())
    try:
        db.add(db_product)
        db.commit()          # commit réel
        db.refresh(db_product)
    except:
        db.rollback()        # rollback si erreur
        raise
    return db_product

# Ajouter plusieurs produits
def create_multiple_products(db: Session, products: list):
    db_products = []
    try:
        for product in products:
            db_product = models.Product(**product.dict())
            db.add(db_product)
            db_products.append(db_product)
        db.commit()
        for p in db_products:
            db.refresh(p)
    except:
        db.rollback()
        raise
    return db_products

# Récupérer tous les produits
def get_products(db: Session):
    return db.query(Product).all()

# Mettre à jour trending
def update_trending(db: Session, product_id: int, value: int):
    product = db.query(Product).filter(Product.id == product_id).first()
    if product:
        try:
            product.trending = value
            db.commit()
            db.refresh(product)
        except:
            db.rollback()
            raise
    return product