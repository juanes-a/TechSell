from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.negocio.perfil_negocio import ModalidadNegocio, TonoBotEnum


class PerfilNegocioBase(BaseModel):
    nombre_negocio:      Optional[str]              = None
    descripcion:         Optional[str]              = None
    modalidad:           Optional[ModalidadNegocio] = None
    direccion:           Optional[str]              = None
    ciudad:              Optional[str]              = None
    barrio:              Optional[str]              = None
    horario_atencion:    Optional[str]              = None
    telefono:            Optional[str]              = None
    whatsapp:            Optional[str]              = None
    instagram_url:       Optional[str]              = None
    facebook_url:        Optional[str]              = None
    acepta_nequi:        Optional[bool]             = None
    acepta_daviplata:    Optional[bool]             = None
    acepta_transferencia: Optional[bool]            = None
    acepta_efectivo:     Optional[bool]             = None
    acepta_credito:      Optional[bool]             = None
    otros_metodos_pago:  Optional[str]              = None
    hace_domicilios:     Optional[bool]             = None
    costo_domicilio:     Optional[float]            = None
    politica_garantia:   Optional[str]              = None
    politica_devolucion: Optional[str]              = None
    tono_bot:            Optional[TonoBotEnum]      = None
    mensaje_bienvenida:  Optional[str]              = None
    preguntas_frecuentes: Optional[str]             = None


class PerfilNegocioCrear(PerfilNegocioBase):
    pass


class PerfilNegocioActualizar(PerfilNegocioBase):
    pass


class PerfilNegocioRespuesta(PerfilNegocioBase):
    id:            int
    negocio_id:    int
    creado_en:     datetime
    actualizado_en: Optional[datetime] = None

    class Config:
        from_attributes = True
