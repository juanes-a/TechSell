from sqlalchemy import Column, Integer, String, Boolean, Numeric, Enum, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class EstadoProducto(enum.Enum):
    disponible = "disponible"
    reservado = "reservado"
    vendido = "vendido"
    pausado = "pausado"


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True, index=True)
    negocio_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True, index=True)
    nombre = Column(String(200), nullable=False)
    categoria_id = Column(Integer, ForeignKey("categorias.id"), nullable=True, index=True)
    marca = Column(String(100))
    modelo = Column(String(100))
    precio = Column(Numeric(12, 2), nullable=False)
    precio_negociable = Column(Boolean, default=False)
    precio_minimo = Column(Numeric(12, 2), nullable=True)
    descripcion_tecnica = Column(String(1000))
    estado = Column(Enum(EstadoProducto), default=EstadoProducto.disponible)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now())

    categoria_obj = relationship("Categoria", back_populates="productos")
    fotos = relationship("FotoProducto", back_populates="producto", cascade="all, delete-orphan")
    publicaciones = relationship("Publicacion", back_populates="producto", cascade="all, delete-orphan")
    conversaciones = relationship("Conversacion", back_populates="producto", cascade="all, delete-orphan")
