from sqlalchemy import Column, Integer, String, Boolean, Enum, DateTime, ForeignKey, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class TipoContenido(enum.Enum):
    imagen = "imagen"
    video = "video"


class FormatoContenido(enum.Enum):
    post = "post"
    story = "story"
    banner = "banner"
    reel = "reel"


class EstadoContenido(enum.Enum):
    pendiente = "pendiente"
    generando = "generando"
    listo = "listo"
    aprobado = "aprobado"
    publicado = "publicado"
    error = "error"


class ContenidoAutomatico(Base):
    __tablename__ = "contenido_automatico"

    id = Column(Integer, primary_key=True, index=True)
    negocio_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False, index=True)

    # Input
    imagen_base_url = Column(String(500), nullable=False)
    idea_usuario = Column(String(1000), nullable=False)
    prompt_generado = Column(String(2000), nullable=False)

    # Config
    tipo = Column(Enum(TipoContenido), nullable=False)
    estilo = Column(String(100), nullable=False)
    formato = Column(Enum(FormatoContenido), nullable=False)
    duracion_video = Column(Integer, nullable=True)
    tipo_publicacion = Column(String(20), default="post")  # post|reel|story

    # Programación
    dias_semana = Column(String(50), nullable=False)  # JSON: ["lunes", "miercoles"]
    hora_publicacion = Column(String(10), nullable=False)
    plataformas = Column(String(50), nullable=False)  # JSON: ["facebook", "instagram"]
    auto_publicar = Column(Boolean, default=False)

    # Output
    resultado_url = Column(String(500), nullable=True)
    estado = Column(Enum(EstadoContenido), default=EstadoContenido.pendiente)
    error_mensaje = Column(String(500), nullable=True)
    costo_usd = Column(Numeric(10, 6), nullable=True)

    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    negocio = relationship("Usuario", foreign_keys=[negocio_id])
    producto = relationship("Producto", foreign_keys=[producto_id])
