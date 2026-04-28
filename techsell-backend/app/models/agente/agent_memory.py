from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, JSON, Float,
    DateTime, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base  # ajusta el import a tu proyecto


class AgentProcedure(Base):
    """
    Un procedimiento aprendido por el agente.
    Cada fila = \"cuando el cliente pregunta X, hacer Y y responder Z\".
    """
    __tablename__ = "agent_procedures"

    id              = Column(Integer, primary_key=True)
    negocio_id      = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)

    # Clasificación de la intención
    intent          = Column(String(100), nullable=False, index=True)
    # Ej: "consulta_precio", "disponibilidad", "negociacion", "domicilio", "garantia"

    # Ejemplos de frases que activaron este procedimiento (para matching)
    trigger_keywords = Column(JSON, default=list)
    # Ej: ["precio", "cuanto vale", "cuánto cuesta", "valor"]

    # Qué pasos siguió el agente (trazabilidad)
    steps           = Column(JSON, default=list)
    # Ej: [{"step": "consultar_catalogo", "resultado": "encontró producto"}]

    # Cómo respondió exitosamente (template reutilizable)
    response_pattern = Column(Text, nullable=True)
    # Ej: "El precio de {producto} es ${precio}. ¿Te interesa apartar uno?"

    # Metadata de aprendizaje
    success_count   = Column(Integer, default=1)
    last_used_at    = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    created_at      = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    is_active       = Column(Boolean, default=True)

    # Relación (opcional, para acceso inverso)
    # negocio = relationship("Usuario", back_populates="procedures")


class AgentReasoningLog(Base):
    """
    Log de cada decisión del agente (para debuggear y mejorar el sistema).
    """
    __tablename__ = "agent_reasoning_logs"

    id               = Column(Integer, primary_key=True)
    negocio_id       = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    conversacion_id  = Column(Integer, ForeignKey("conversaciones.id"), nullable=True)

    intent_detected  = Column(String(100), nullable=True)
    procedure_used   = Column(Integer, ForeignKey("agent_procedures.id"), nullable=True)
    # None = el agente resolvió desde cero (primera vez)

    input_mensaje    = Column(Text, nullable=True)
    output_respuesta = Column(Text, nullable=True)
    reasoning_steps  = Column(JSON, default=list)

    created_at       = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
