from app.database import SessionLocal
from app import crud, schemas

db = SessionLocal()
try:
    product = schemas.ProductCreate(
        name="Produit Test",
        nombre_clics=10,
        nombre_achats=5,
        note_moyenne=4.0,
        nombre_partages=2,
        trending=0
    )
    db_product = crud.create_product(db, product)
    print(f"Produit ajouté : {db_product.id} - {db_product.name}")
finally:
    db.commit()  # <-- commit avant de fermer
    db.close()