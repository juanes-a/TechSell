from pydantic import BaseModel, EmailStr
from datetime import datetime
from app.models.auth.usuario import RolUsuario


class UsuarioCrear(BaseModel):
    nombre: str
    email: EmailStr
    password: str
    rol: RolUsuario = RolUsuario.negocio


class UsuarioLogin(BaseModel):
    email: EmailStr
    password: str


class UsuarioRespuesta(BaseModel):
    id: int
    nombre: str
    email: str
    rol: RolUsuario
    activo: bool
    creado_en: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    usuario: UsuarioRespuesta
