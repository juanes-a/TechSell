from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class SlotConfig(BaseModel):
    dia: str  # lunes|martes|miercoles|jueves|viernes|sabado|domingo
    hora: str  # "18:00"
    modo: str  # llamativo|informativo|lifestyle|conceptual
    tipo: str  # imagen|video
    plataformas: List[str]  # ["facebook", "instagram"]


class PilotoAutomaticoCreate(BaseModel):
    producto_id: int
    semanas: int
    slots_config: List[SlotConfig]
    modo_revision: str  # "revisar" or "automatico"


class PilotoAutomaticoRespuesta(BaseModel):
    id: int
    negocio_id: int
    producto_id: int
    semanas: int
    slots_config: str  # JSON string
    modo_revision: str
    activo: bool
    semana_actual: int
    total_publicaciones: int
    publicaciones_generadas: int
    publicaciones_exitosas: int
    fecha_inicio: datetime
    fecha_fin: datetime
    creado_en: datetime

    model_config = {"from_attributes": True}


class PilotoAutomaticoDetalle(PilotoAutomaticoRespuesta):
    producto_nombre: Optional[str] = None
    producto_foto: Optional[str] = None
