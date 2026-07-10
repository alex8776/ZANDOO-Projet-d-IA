from sqlalchemy import Column, Integer, Float, String
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    nombre_clics = Column(Integer)
    nombre_achats = Column(Integer)
    note_moyenne = Column(Float)
    nombre_partages = Column(Integer)
    trending = Column(Integer, default=0)
