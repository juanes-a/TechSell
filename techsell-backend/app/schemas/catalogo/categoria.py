from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class CategoriaCrear(BaseModel):
    nombre: str
    emoji: str = "📦"


class CategoriaRespuesta(BaseModel):
    id: int
    nombre: str
    emoji: str
    negocio_id: Optional[int] = None
    creado_en: datetime

    model_config = {"from_attributes": True}
