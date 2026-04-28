from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.mensajes.conversacion import Conversacion
from app.models.catalogo.producto import Producto, EstadoProducto
from app.models.publicaciones.publicacion import Publicacion, EstadoPublicacion
from app.models.auth.usuario import Usuario, RolUsuario

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


class StatsRespuesta(BaseModel):
    total_productos: int
    total_publicaciones: int
    mensajes_pendientes: int
    vendidos_mes: int


@router.get("/stats", response_model=StatsRespuesta)
def obtener_stats(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    es_superadmin = current_user.rol == RolUsuario.superadmin

    def filtro(q, modelo):
        if not es_superadmin:
            q = q.filter(modelo.negocio_id == current_user.id)
        return q

    total_productos = filtro(
        db.query(Producto).filter(Producto.estado == EstadoProducto.disponible),
        Producto,
    ).count()

    total_publicaciones = filtro(
        db.query(Publicacion).filter(Publicacion.estado == EstadoPublicacion.publicado),
        Publicacion,
    ).count()

    mensajes_pendientes = filtro(
        db.query(Conversacion).filter(
            Conversacion.requiere_humano == True,
            Conversacion.activa == True,
        ),
        Conversacion,
    ).count()

    inicio_mes = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    vendidos_mes = filtro(
        db.query(Producto).filter(
            Producto.estado == EstadoProducto.vendido,
            Producto.creado_en >= inicio_mes,
        ),
        Producto,
    ).count()

    return StatsRespuesta(
        total_productos=total_productos,
        total_publicaciones=total_publicaciones,
        mensajes_pendientes=mensajes_pendientes,
        vendidos_mes=vendidos_mes,
    )
