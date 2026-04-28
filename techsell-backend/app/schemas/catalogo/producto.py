from pydantic import BaseModel
from decimal import Decimal
from typing import Optional, List
from datetime import datetime
from fastapi import Form
from app.models.catalogo.producto import EstadoProducto


class FotoProductoInfo(BaseModel):
    id: int
    url_cloudinary: str
    es_principal: bool
    orden: int

    model_config = {"from_attributes": True}


class CategoriaInfo(BaseModel):
    id: int
    nombre: str
    emoji: str

    model_config = {"from_attributes": True}


class ProductoBase(BaseModel):
    nombre: str
    categoria_id: Optional[int] = None
    marca: Optional[str] = None
    modelo: Optional[str] = None
    precio: Decimal
    precio_negociable: bool = False
    precio_minimo: Optional[Decimal] = None
    descripcion_tecnica: Optional[str] = None


class ProductoCrear(ProductoBase):
    @classmethod
    def as_form(
        cls,
        nombre: str = Form(...),
        categoria_id: Optional[int] = Form(None),
        marca: Optional[str] = Form(None),
        modelo: Optional[str] = Form(None),
        precio: Decimal = Form(...),
        precio_negociable: bool = Form(False),
        precio_minimo: Optional[Decimal] = Form(None),
        descripcion_tecnica: Optional[str] = Form(None),
    ):
        return cls(
            nombre=nombre,
            categoria_id=categoria_id,
            marca=marca,
            modelo=modelo,
            precio=precio,
            precio_negociable=precio_negociable,
            precio_minimo=precio_minimo,
            descripcion_tecnica=descripcion_tecnica,
        )


class ProductoActualizar(BaseModel):
    nombre: Optional[str] = None
    categoria_id: Optional[int] = None
    marca: Optional[str] = None
    modelo: Optional[str] = None
    precio: Optional[Decimal] = None
    precio_negociable: Optional[bool] = None
    precio_minimo: Optional[Decimal] = None
    descripcion_tecnica: Optional[str] = None
    estado: Optional[EstadoProducto] = None


class ProductoRespuesta(ProductoBase):
    id: int
    negocio_id: Optional[int] = None
    estado: EstadoProducto
    creado_en: datetime
    categoria_obj: Optional[CategoriaInfo] = None
    fotos: List[FotoProductoInfo] = []
    foto_principal: Optional[str] = None

    model_config = {"from_attributes": True}

    @classmethod
    def model_validate(cls, obj, **kwargs):
        instance = super().model_validate(obj, **kwargs)
        if hasattr(obj, "fotos"):
            # Include full fotos array
            instance.fotos = [FotoProductoInfo.model_validate(f) for f in obj.fotos]
            # Also compute foto_principal for convenience
            principal = next((f for f in obj.fotos if f.es_principal), None)
            if principal is None and obj.fotos:
                principal = obj.fotos[0]
            instance.foto_principal = principal.url_cloudinary if principal else None
        return instance
