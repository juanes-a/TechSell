from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.database import Base


class AgenteConfig(Base):
    """Configuration for the cookie-based messaging agent per business."""
    __tablename__ = "agente_config"

    id                  = Column(Integer, primary_key=True, index=True)
    negocio_id          = Column(Integer, ForeignKey("usuarios.id"), unique=True, nullable=False)
    # Facebook Messenger — reuses MarketplaceCuenta cookies
    fb_activo           = Column(Boolean, default=False)
    # Instagram DMs — separate IG session cookies
    ig_activo           = Column(Boolean, default=False)
    ig_cookies_cifradas = Column(Text, nullable=True)
    ig_perfil_nombre    = Column(String(200), nullable=True)
    # Facebook end-to-end encryption PIN (stored encrypted)
    fb_pin_cifrado      = Column(Text, nullable=True)
    # Scheduler
    intervalo_minutos   = Column(Integer, default=30)
    activo              = Column(Boolean, default=False)   # periodic auto-sync
    creado_en           = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en      = Column(DateTime(timezone=True), onupdate=func.now())


class AgenteSyncLog(Base):
    """Log of each sync run (for the activity panel)."""
    __tablename__ = "agente_sync_logs"

    id                  = Column(Integer, primary_key=True, index=True)
    negocio_id          = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    plataforma          = Column(String(20))        # 'facebook' | 'instagram' | 'ambas'
    estado              = Column(String(20))        # 'ejecutando' | 'completado' | 'error'
    mensajes_procesados = Column(Integer, default=0)
    respuestas_enviadas = Column(Integer, default=0)
    error_mensaje       = Column(Text, nullable=True)
    iniciado_en         = Column(DateTime(timezone=True), server_default=func.now())
    finalizado_en       = Column(DateTime(timezone=True), nullable=True)
