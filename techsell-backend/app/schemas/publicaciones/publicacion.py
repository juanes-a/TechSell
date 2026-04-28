from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.publicaciones.publicacion import PlataformaPublicacion, EstadoPublicacion

class MediaAttachment(BaseModel):
    url: str
    media_type: str # "image" or "video"


class PublicacionCreate(BaseModel):
    producto_id: int
    tipo_publicacion: str  # "post" | "reel" | "story"
    plataforma: str  # "facebook" | "instagram"
    texto_generado: Optional[str] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    media_attachments: Optional[List[MediaAttachment]] = None
    publicar_en: Optional[datetime] = None
    auto_publicar: bool = False


class PublicacionActualizar(BaseModel):
    media_attachments: Optional[List[MediaAttachment]] = None
    texto_generado: Optional[str] = None
    imagen_url: Optional[str] = None
    video_url: Optional[str] = None
    plataforma: Optional[PlataformaPublicacion] = None
    publicar_en: Optional[datetime] = None
    estado: Optional[EstadoPublicacion] = None
    formato: Optional[str] = None  # "post" | "story" | "reel"


class PublicacionRespuesta(BaseModel):
    media_attachments: Optional[List[MediaAttachment]] = None
    id: int
    producto_id: int
    negocio_id: Optional[int] = None
    plataforma: PlataformaPublicacion
    formato: Optional[str] = None
    tipo_publicacion: Optional[str] = None
    texto_generado: Optional[str] = None
    meta_post_id: Optional[str] = None
    estado: EstadoPublicacion
    publicado_en: Optional[datetime] = None
    imagen_url: Optional[str] = None  # NEW
    video_url: Optional[str] = None
    creado_en: datetime
    piloto_id: Optional[int] = None
    piloto_slot_key: Optional[str] = None
    auto_publicar: bool = False
    publicar_en: Optional[datetime] = None
    contenido_automatico_id: Optional[int] = None
    costo_usd: Optional[Decimal] = None

    class Config:
        from_attributes = True


class GenerarTextoRequest(BaseModel):
    producto_id: int
    plataforma: str  # "facebook" | "instagram"


class PublicacionDesdeContenidoRequest(BaseModel):
    contenido_automatico_id: int
    plataforma: str
    publicar_en: Optional[datetime] = None
    auto_publicar: bool = False


class PublicarAhoraResponse(BaseModel):
    publicacion: PublicacionRespuesta


class GenerarContenidoProductoRequest(BaseModel):
    formatos: List[str]


class EditarMediaIARequest(BaseModel):
    image_url: str
    prompt: str
    formato: Optional[str] = "post"
    producto_id: Optional[int] = None
