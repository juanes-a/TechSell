from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Text, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class PlataformaConversacion(enum.Enum):
    facebook  = "facebook"
    instagram = "instagram"
    whatsapp  = "whatsapp"


class ModoHandoff(enum.Enum):
    bot      = "bot"       # IA responde sola
    asistido = "asistido"  # IA responde pero con instrucción del dueño como guía
    manual   = "manual"    # El dueño responde directamente, IA no interviene
    pausado  = "pausado"   # Bot pausado — guarda mensajes pero no responde ni envía nada


class Conversacion(Base):
    __tablename__ = "conversaciones"

    id              = Column(Integer, primary_key=True, index=True)
    negocio_id      = Column(Integer, ForeignKey("usuarios.id"), nullable=True, index=True)
    sender_id       = Column(String(200), nullable=False)
    nombre_cliente  = Column(String(200))
    plataforma      = Column(Enum(PlataformaConversacion), nullable=False)
    producto_id     = Column(Integer, ForeignKey("productos.id"), nullable=True)
    requiere_humano = Column(Boolean, default=False)
    activa          = Column(Boolean, default=True)
    modo_handoff    = Column(Enum(ModoHandoff), default=ModoHandoff.bot, nullable=False)
    instruccion_humano = Column(Text, nullable=True)
    creado_en       = Column(DateTime(timezone=True), server_default=func.now())

    producto  = relationship("Producto", back_populates="conversaciones")
    mensajes  = relationship("MensajeConversacion", back_populates="conversacion", cascade="all, delete-orphan",
                             order_by="MensajeConversacion.creado_en.asc()")


class MensajeConversacion(Base):
    __tablename__ = "mensajes_conversacion"

    id               = Column(Integer, primary_key=True, index=True)
    conversacion_id  = Column(Integer, ForeignKey("conversaciones.id"), nullable=False)
    # 'cliente' | 'bot' | 'humano' | 'instruccion'
    tipo             = Column(String(20), nullable=False)
    texto            = Column(Text, nullable=False)
    creado_en        = Column(DateTime(timezone=True), server_default=func.now())

    conversacion = relationship("Conversacion", back_populates="mensajes")
