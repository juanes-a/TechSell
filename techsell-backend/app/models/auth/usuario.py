from sqlalchemy import Column, Integer, String, Boolean, Enum, DateTime
from sqlalchemy.sql import func
from app.database import Base
import enum


class RolUsuario(enum.Enum):
    superadmin = "superadmin"
    negocio = "negocio"


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False, index=True)
    password_hash = Column(String(200), nullable=False)
    rol = Column(Enum(RolUsuario), nullable=False, default=RolUsuario.negocio)
    activo = Column(Boolean, default=True)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())

    # WhatsApp — instancia propia en Evolution API
    whatsapp_instance  = Column(String(200), nullable=True)
    whatsapp_number    = Column(String(30),  nullable=True)
    whatsapp_connected = Column(Boolean, default=False)

    # Meta — página de Facebook/Instagram asociada
    meta_page_id = Column(String(100), nullable=True)

