from sqlalchemy import (
    Column, Integer, String, Boolean, Numeric, Text, Enum, DateTime, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class ModalidadNegocio(enum.Enum):
    presencial = "presencial"
    virtual    = "virtual"
    ambas      = "ambas"


class TonoBotEnum(enum.Enum):
    formal    = "formal"
    casual    = "casual"
    amigable  = "amigable"


class PerfilNegocio(Base):
    __tablename__ = "perfil_negocio"
    __table_args__ = (UniqueConstraint("negocio_id", name="uq_perfil_negocio"),)

    id          = Column(Integer, primary_key=True, index=True)
    negocio_id  = Column(Integer, ForeignKey("usuarios.id"), nullable=False, unique=True, index=True)

    # Identidad
    nombre_negocio = Column(String(200))
    descripcion    = Column(Text)
    modalidad      = Column(Enum(ModalidadNegocio), default=ModalidadNegocio.ambas)

    # Ubicación y contacto
    direccion       = Column(String(300))
    ciudad          = Column(String(100))
    barrio          = Column(String(100))
    horario_atencion = Column(String(300))
    telefono        = Column(String(30))
    whatsapp        = Column(String(30))
    instagram_url   = Column(String(300))
    facebook_url    = Column(String(300))

    # Métodos de pago
    acepta_nequi         = Column(Boolean, default=False)
    acepta_daviplata     = Column(Boolean, default=False)
    acepta_transferencia = Column(Boolean, default=False)
    acepta_efectivo      = Column(Boolean, default=True)
    acepta_credito       = Column(Boolean, default=False)
    otros_metodos_pago   = Column(String(500))

    # Domicilios
    hace_domicilios = Column(Boolean, default=False)
    costo_domicilio = Column(Numeric(10, 2), nullable=True)

    # Políticas
    politica_garantia   = Column(Text)
    politica_devolucion = Column(Text)

    # Bot
    tono_bot            = Column(Enum(TonoBotEnum), default=TonoBotEnum.amigable)
    mensaje_bienvenida  = Column(Text)
    preguntas_frecuentes = Column(Text)  # JSON serializado como texto

    creado_en     = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now())

    negocio = relationship("Usuario", backref="perfil_negocio")
