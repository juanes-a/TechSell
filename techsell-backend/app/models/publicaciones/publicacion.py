from sqlalchemy import Column, Integer, String, Enum, DateTime, ForeignKey, Text, Boolean, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum
from sqlalchemy.dialects.postgresql import JSON

class PlataformaPublicacion(enum.Enum):
    facebook = "facebook"
    instagram = "instagram"

class EstadoPublicacion(enum.Enum):
    borrador   = "borrador"
    programada = "programada"
    lista      = "lista"
    publicado  = "publicado"
    eliminado  = "eliminado"


class Publicacion(Base):
    __tablename__ = "publicaciones"

    id          = Column(Integer, primary_key=True, index=True)
    negocio_id  = Column(Integer, ForeignKey("usuarios.id"), nullable=True, index=True)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    plataforma  = Column(Enum(PlataformaPublicacion), nullable=False)
    texto_generado = Column(Text, nullable=True)          # nullable while in programada state
    meta_post_id   = Column(String(200))
    estado         = Column(Enum(EstadoPublicacion), default=EstadoPublicacion.borrador)
    publicado_en   = Column(DateTime(timezone=True))
    eliminar_en    = Column(DateTime(timezone=True))
    creado_en      = Column(DateTime(timezone=True), server_default=func.now())

    # --- New fields ---
    formato                 = Column(String(20), nullable=True, default="post")  # "post" or "story"
    tipo_publicacion = Column(String(20), default="post")  
    # Values: "post" | "reel" | "story"
    imagen_url              = Column(String(500), nullable=True)
    video_url = Column(String(500), nullable=True)
    media_attachments = Column(JSON, nullable=True) # For carousel posts, list of {url, media_type}
    piloto_id               = Column(Integer, ForeignKey("piloto_automatico.id"), nullable=True, index=True)
    piloto_slot_key         = Column(String(200), nullable=True, index=True)
    auto_publicar           = Column(Boolean, default=False, server_default='false')
    publicar_en             = Column(DateTime(timezone=True), nullable=True)
    contenido_automatico_id = Column(Integer, ForeignKey("contenido_automatico.id"), nullable=True)
    costo_usd               = Column(Numeric(10, 6), nullable=True)

    producto = relationship("Producto", back_populates="publicaciones")
