from fastapi import FastAPI, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.database import engine, Base, SessionLocal
from app import models, schemas, crud
from app.ml_model import TrendingModel

# --- Instance FastAPI ---
app = FastAPI()

# --- Monter le dossier static pour Bootstrap et JS ---
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# --- Créer les tables si elles n'existent pas ---
Base.metadata.create_all(bind=engine)

# --- Modèle IA ---
ml_model = TrendingModel()

# --- Templates ---
templates = Jinja2Templates(directory="app/templates")

# --- Dépendance DB ---
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Routes ---

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
   return templates.TemplateResponse(request, "index.html", {"request": request})

# Ajouter un produit (single)
@app.post("/products/", response_model=schemas.ProductResponse)
def create_product(product: schemas.ProductCreate, db: Session = Depends(get_db)):
    return crud.create_product(db, product)

# Ajouter plusieurs produits
@app.post("/products/bulk")
def create_bulk(data: schemas.ProductCreateList, db: Session = Depends(get_db)):
    return crud.create_multiple_products(db, data.products)

# Voir tous les produits
@app.get("/products/", response_model=list[schemas.ProductResponse])
def read_products(db: Session = Depends(get_db)):
    return crud.get_products(db)

# Filtrer produits par tendance (0 = non tendance, 1 = tendance)
@app.get("/products/filter/{trending_value}", response_model=list[schemas.ProductResponse])
def filter_products(trending_value: int, db: Session = Depends(get_db)):
    return db.query(models.Product).filter(models.Product.trending == trending_value).all()

# Supprimer un produit
@app.delete("/products/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        return {"message": "Produit non trouvé"}
    db.delete(product)
    db.commit()
    return {"message": "Produit supprimé"}

# Entraîner le modèle
@app.post("/train")
def train_model(db: Session = Depends(get_db)):
    products = crud.get_products(db)
    if len(products) == 0:
        return {"message": "Aucun produit dans la base pour entraîner le modèle."}
    ml_model.train(products)
    return {"message": "Modèle entraîné avec succès"}

# Prédire la tendance d’un produit
@app.post("/predict/{product_id}")
def predict(product_id: int, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        return {"prediction": None, "message": "Produit non trouvé"}
    prediction = ml_model.predict(product)
    crud.update_trending(db, product_id, prediction)
    return {"prediction": prediction}