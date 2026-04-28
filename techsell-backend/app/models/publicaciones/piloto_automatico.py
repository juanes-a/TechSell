from sqlalchemy import Column, Integer, String, Boolean, Enum, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class ModoRevision(enum.Enum):
    revisar = "revisar"
    automatico = "automatico"


class PilotoAutomatico(Base):
    __tablename__ = "piloto_automatico"

    id = Column(Integer, primary_key=True, index=True)
    negocio_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False, index=True)

    # Config
    semanas = Column(Integer, nullable=False)
    slots_config = Column(Text, nullable=False)  # JSON array of slots
    modo_revision = Column(Enum(ModoRevision), nullable=False)

    # Status
    activo = Column(Boolean, default=True, nullable=False)
    semana_actual = Column(Integer, default=1, nullable=False)
    total_publicaciones = Column(Integer, nullable=False)
    publicaciones_generadas = Column(Integer, default=0, nullable=False)
    publicaciones_exitosas = Column(Integer, default=0, nullable=False)

    # Dates
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin = Column(DateTime(timezone=True), nullable=False)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    negocio = relationship("Usuario", foreign_keys=[negocio_id])
    producto = relationship("Producto", foreign_keys=[producto_id])
