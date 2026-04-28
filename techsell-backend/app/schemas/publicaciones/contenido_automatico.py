from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.publicaciones.contenido_automatico import TipoContenido, FormatoContenido, EstadoContenido
from typing import Literal


class GenerarPromptRequest(BaseModel):
    idea_usuario: str
    producto_id: int
    modo: str = "llamativo"  # llamativo|informativo|lifestyle|conceptual


class GenerarPromptResponse(BaseModel):
    prompt_generado: str


class ContenidoAutomaticoCreate(BaseModel):
    formato: Literal["post", "story"] = "post"
    producto_id: int
    imagen_base_url: str
    idea_usuario: str = ""
    prompt_generado: str = ""
    tipo: str = "imagen"  # "imagen" or "video"
    formato: str = "post"  # "post" or "story"
    tipo_publicacion: str = "post"  # post|reel|story
    modo: str = "llamativo"  # llamativo|informativo|lifestyle|conceptual
    duracion_video: Optional[int] = None
    dias_semana: str = "[]"  # JSON string
    hora_publicacion: str = "18:00"
    plataformas: str = "[]"  # JSON string
    auto_publicar: bool = False


class ProductoInfo(BaseModel):
    id: int
    nombre: str
    marca: Optional[str] = None
    modelo: Optional[str] = None

    model_config = {"from_attributes": True}


class ContenidoAutomaticoRespuesta(BaseModel):
    id: int
    negocio_id: int
    producto_id: int
    producto: Optional[ProductoInfo] = None
    imagen_base_url: str
    idea_usuario: str
    prompt_generado: str
    tipo: str  # "imagen" or "video"
    modo: str  # Maps from estilo in DB
    formato: str
    duracion_video: Optional[int] = None
    dias_semana: str
    hora_publicacion: str
    plataformas: str
    auto_publicar: bool
    resultado_url: Optional[str] = None
    estado: str  # EstadoContenido as string
    error_mensaje: Optional[str] = None
    costo_usd: Optional[Decimal] = None
    creado_en: datetime

    @classmethod
    def from_orm(cls, obj):
        return cls(
            id=obj.id,
            negocio_id=obj.negocio_id,
            producto_id=obj.producto_id,
            producto=ProductoInfo.model_validate(obj.producto) if obj.producto else None,
            imagen_base_url=obj.imagen_base_url,
            idea_usuario=obj.idea_usuario,
            prompt_generado=obj.prompt_generado,
            tipo=obj.tipo.value,  # Enum to string
            modo=obj.estilo,  # Map estilo -> modo for frontend
            formato=obj.formato.value,
            duracion_video=obj.duracion_video,
            dias_semana=obj.dias_semana,
            hora_publicacion=obj.hora_publicacion,
            plataformas=obj.plataformas,
            auto_publicar=obj.auto_publicar,
            resultado_url=obj.resultado_url,
            estado=obj.estado.value,  # Enum to string
            error_mensaje=obj.error_mensaje,
            costo_usd=obj.costo_usd,
            creado_en=obj.creado_en,
        )

    model_config = {"from_attributes": True}


class EstadoResponse(BaseModel):
    id: int
    estado: EstadoContenido
    resultado_url: Optional[str] = None
    error_mensaje: Optional[str] = None
    costo_usd: Optional[Decimal] = None


class PublicarContenidoRequest(BaseModel):
    plataformas: List[str]  # ["facebook", "instagram"]
