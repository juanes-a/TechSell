from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.models.mensajes.conversacion import PlataformaConversacion, ModoHandoff


class MensajeRespuesta(BaseModel):
    id:        int
    tipo:      str
    texto:     str
    creado_en: datetime

    class Config:
        from_attributes = True


class ConversacionCrear(BaseModel):
    sender_id:      str
    nombre_cliente: Optional[str] = None
    plataforma:     PlataformaConversacion
    producto_id:    Optional[int] = None
    mensaje:        str


class ConversacionRespuesta(BaseModel):
    id:                 int
    sender_id:          str
    nombre_cliente:     Optional[str] = None
    plataforma:         PlataformaConversacion
    producto_id:        Optional[int] = None
    requiere_humano:    bool
    activa:             bool
    modo_handoff:       ModoHandoff
    instruccion_humano: Optional[str] = None
    creado_en:          datetime
    mensajes:           List[MensajeRespuesta] = []

    class Config:
        from_attributes = True


class RespuestaBot(BaseModel):
    conversacion_id:  int
    respuesta:        Optional[str] = None
    requiere_humano:  bool
    esperando_humano: bool = False   # True cuando modo = 'manual'


# ── Nuevos schemas de entrada ──────────────────────────────────────────

class CambiarModoBody(BaseModel):
    modo: ModoHandoff


class InstruccionBody(BaseModel):
    instruccion: str


class MensajeHumanoBody(BaseModel):
    texto: str
