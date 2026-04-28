from sqlalchemy import Column, Integer, String, Boolean, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from app.database import Base


class MarketplaceCuenta(Base):
    __tablename__ = "marketplace_cuentas"

    id              = Column(Integer, primary_key=True, index=True)
    negocio_id      = Column(Integer, ForeignKey("usuarios.id"), unique=True, nullable=False)
    cookies_cifradas = Column(Text, nullable=True)
    perfil_nombre   = Column(String(200), nullable=True)   # nombre de la cuenta FB
    conectado       = Column(Boolean, default=False)
    creado_en       = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en  = Column(DateTime(timezone=True), onupdate=func.now())


class MarketplaceCategoria(Base):
    __tablename__ = "marketplace_categorias"

    id     = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), unique=True, nullable=False, index=True)


class MarketplaceCampo(Base):
    __tablename__ = "marketplace_campos"

    id           = Column(Integer, primary_key=True, index=True)
    categoria_id = Column(Integer, ForeignKey("marketplace_categorias.id", ondelete="CASCADE"), nullable=False)
    nombre       = Column(String(200), nullable=False)
    tipo         = Column(String(50), default="text")   # text | select | number | checkbox
    opciones     = Column(JSON, nullable=True)           # lista de strings para tipo select
    requerido    = Column(Boolean, default=False)


class MarketplacePublicacion(Base):
    __tablename__ = "marketplace_publicaciones"

    id              = Column(Integer, primary_key=True, index=True)
    negocio_id      = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    producto_id     = Column(Integer, nullable=True)
    producto_nombre = Column(String(300), nullable=False)
    producto_precio = Column(Float, nullable=False)
    foto_url        = Column(String(500), nullable=True)
    estado          = Column(String(50), default="publicando")  # publicando | publicado | error
    job_id          = Column(String(100), nullable=True)
    error_msg       = Column(Text, nullable=True)
    creado_en       = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en  = Column(DateTime(timezone=True), onupdate=func.now())
