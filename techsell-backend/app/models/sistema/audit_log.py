from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.database import Base


class AuditLog(Base):
    """Registro inmutable de acciones sensibles realizadas por usuarios."""
    __tablename__ = "audit_logs"

    id          = Column(Integer, primary_key=True, index=True)
    negocio_id  = Column(Integer, ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True, index=True)
    accion      = Column(String(100), nullable=False, index=True)   # ej: "meta_config.update", "handoff.change"
    recurso     = Column(String(200), nullable=True)                 # ej: "publicacion:42", "conversacion:7"
    detalle     = Column(Text, nullable=True)                        # JSON / texto libre
    ip          = Column(String(45), nullable=True)                  # IPv4 o IPv6
    creado_en   = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
