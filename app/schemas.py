from pydantic import BaseModel
from typing import List

# =========================
# Schéma pour créer un produit
# =========================
class ProductCreate(BaseModel):
    name: str
    nombre_clics: int
    nombre_achats: int
    note_moyenne: float
    nombre_partages: int
    trending: int


# =========================
# Schéma pour afficher un produit
# =========================
class ProductResponse(ProductCreate):
    id: int

    class Config:
        from_attributes = True


# =========================
# Schéma pour ajout multiple
# =========================
class ProductCreateList(BaseModel):
    products: List[ProductCreate]
