from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class MetaConfig(Base):
    __tablename__ = "meta_config"

    id          = Column(Integer, primary_key=True, index=True)
    negocio_id  = Column(Integer, ForeignKey("usuarios.id"), nullable=False, unique=True, index=True)

    # Facebook Messenger
    page_access_token = Column(String(500), nullable=True)
    page_id           = Column(String(100), nullable=True)
    app_secret        = Column(String(200), nullable=True)

    # Instagram Direct
    ig_access_token = Column(String(500), nullable=True)
    ig_user_id      = Column(String(100), nullable=True)

    # Estado de activación
    facebook_activo  = Column(Boolean, default=False)
    instagram_activo = Column(Boolean, default=False)

    creado_en      = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now())
