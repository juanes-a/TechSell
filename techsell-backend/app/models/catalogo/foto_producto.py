from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class FotoProducto(Base):
    __tablename__ = "fotos_producto"

    id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    url_cloudinary = Column(String(500), nullable=False)
    es_principal = Column(Boolean, default=False)
    orden = Column(Integer, default=0)

    producto = relationship("Producto", back_populates="fotos")