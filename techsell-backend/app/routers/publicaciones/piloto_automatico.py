import logging
import json
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.database import get_db
from app.dependencies import get_current_user
from app.models.publicaciones.piloto_automatico import PilotoAutomatico, ModoRevision
from app.models.catalogo.producto import Producto
from app.models.publicaciones.publicacion import Publicacion, PlataformaPublicacion, EstadoPublicacion
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.publicaciones.piloto_automatico import (
    PilotoAutomaticoCreate,
    PilotoAutomaticoRespuesta,
    PilotoAutomaticoDetalle,
)
from app.services.automatizacion import piloto_service
from app.services.automatizacion.piloto_service import calculate_next_day
from app.services.automatizacion.scheduler import scheduler

logger = logging.getLogger("piloto_automatico")
router = APIRouter(prefix="/api/v1/piloto-automatico", tags=["Piloto Automático"])


@router.post("/activar", response_model=PilotoAutomaticoRespuesta)
def activar_piloto(
    data: PilotoAutomaticoCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Activa un piloto automático para un producto.
    Crea el registro y programa todos los jobs en APScheduler.
    """
    logger.info(f"Activando piloto para producto {data.producto_id}, {data.semanas} semanas")

    # Verify product ownership in query
    q = db.query(Producto).filter(Producto.id == data.producto_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    producto = q.first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    # Calculate dates
    fecha_inicio = datetime.now()
    fecha_fin = fecha_inicio + timedelta(weeks=data.semanas)

    # Calculate total publications
    total_publicaciones = len(data.slots_config) * data.semanas

    # Convert slots to JSON
    slots_json = json.dumps([slot.model_dump() for slot in data.slots_config])

    # Parse modo_revision
    modo_revision = ModoRevision.revisar if data.modo_revision == "revisar" else ModoRevision.automatico

    # Create piloto record
    negocio_id = current_user.id if current_user.rol != RolUsuario.superadmin else producto.negocio_id

    piloto = PilotoAutomatico(
        negocio_id=negocio_id,
        producto_id=data.producto_id,
        semanas=data.semanas,
        slots_config=slots_json,
        modo_revision=modo_revision,
        activo=True,
        semana_actual=1,
        total_publicaciones=total_publicaciones,
        publicaciones_generadas=0,
        publicaciones_exitosas=0,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
    )

    db.add(piloto)
    db.commit()
    db.refresh(piloto)

    logger.info(f"Piloto {piloto.id} creado exitosamente")

    # ── Create Publicacion placeholder records for each slot × week × platform ──
    slots_config = json.loads(slots_json)
    auto_pub = (modo_revision == ModoRevision.automatico)

    for week in range(data.semanas):
        for slot in slots_config:
            execution_time = calculate_next_day(
                slot["dia"], slot["hora"], week, fecha_inicio
            )
            slot_plataformas = slot.get("plataformas", ["facebook"])
            for plat_str in slot_plataformas:
                try:
                    plat_enum = PlataformaPublicacion[plat_str]
                except KeyError:
                    plat_enum = PlataformaPublicacion.facebook

                slot_key = f"piloto_{piloto.id}_week{week}_{slot['dia']}_{slot['hora']}_{plat_str}"
                pub = Publicacion(
                    negocio_id=negocio_id,
                    producto_id=data.producto_id,
                    plataforma=plat_enum,
                    estado=EstadoPublicacion.programada,
                    publicar_en=execution_time,
                    piloto_id=piloto.id,
                    piloto_slot_key=slot_key,
                    auto_publicar=auto_pub,
                )
                db.add(pub)

    try:
        db.commit()
        logger.info(f"Publicacion placeholders creados para piloto {piloto.id}")
    except Exception as e:
        db.rollback()
        logger.error(f"Error creando publicaciones para piloto {piloto.id}: {e}")

    # Schedule jobs
    try:
        piloto_service.schedule_piloto_jobs(piloto, scheduler)
        logger.info(f"Jobs programados para piloto {piloto.id}")
    except Exception as e:
        logger.error(f"Error programando jobs: {e}")
        # Don't fail the request, piloto is created

    return PilotoAutomaticoRespuesta(
        id=piloto.id,
        negocio_id=piloto.negocio_id,
        producto_id=piloto.producto_id,
        semanas=piloto.semanas,
        slots_config=piloto.slots_config,
        modo_revision=piloto.modo_revision.value,
        activo=piloto.activo,
        semana_actual=piloto.semana_actual,
        total_publicaciones=piloto.total_publicaciones,
        publicaciones_generadas=piloto.publicaciones_generadas,
        publicaciones_exitosas=piloto.publicaciones_exitosas,
        fecha_inicio=piloto.fecha_inicio,
        fecha_fin=piloto.fecha_fin,
        creado_en=piloto.creado_en,
    )


@router.get("/", response_model=List[PilotoAutomaticoDetalle])
def listar_pilotos(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todos los pilotos automáticos del negocio actual.
    """
    q = db.query(PilotoAutomatico).options(joinedload(PilotoAutomatico.producto))

    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(PilotoAutomatico.negocio_id == current_user.id)

    pilotos = q.order_by(PilotoAutomatico.creado_en.desc()).all()

    # Build response with producto info
    result = []
    for piloto in pilotos:
        detalle = PilotoAutomaticoDetalle(
            id=piloto.id,
            negocio_id=piloto.negocio_id,
            producto_id=piloto.producto_id,
            semanas=piloto.semanas,
            slots_config=piloto.slots_config,
            modo_revision=piloto.modo_revision.value,
            activo=piloto.activo,
            semana_actual=piloto.semana_actual,
            total_publicaciones=piloto.total_publicaciones,
            publicaciones_generadas=piloto.publicaciones_generadas,
            publicaciones_exitosas=piloto.publicaciones_exitosas,
            fecha_inicio=piloto.fecha_inicio,
            fecha_fin=piloto.fecha_fin,
            creado_en=piloto.creado_en,
            producto_nombre=piloto.producto.nombre if piloto.producto else None,
            producto_foto=piloto.producto.foto_principal if piloto.producto else None,
        )
        result.append(detalle)

    return result


@router.get("/{piloto_id}", response_model=PilotoAutomaticoDetalle)
def obtener_piloto(
    piloto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene el detalle completo de un piloto automático.
    """
    piloto = db.query(PilotoAutomatico).options(
        joinedload(PilotoAutomatico.producto)
    ).filter(PilotoAutomatico.id == piloto_id).first()

    if not piloto:
        raise HTTPException(status_code=404, detail="Piloto no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and piloto.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    return PilotoAutomaticoDetalle(
        id=piloto.id,
        negocio_id=piloto.negocio_id,
        producto_id=piloto.producto_id,
        semanas=piloto.semanas,
        slots_config=piloto.slots_config,
        modo_revision=piloto.modo_revision.value,
        activo=piloto.activo,
        semana_actual=piloto.semana_actual,
        total_publicaciones=piloto.total_publicaciones,
        publicaciones_generadas=piloto.publicaciones_generadas,
        publicaciones_exitosas=piloto.publicaciones_exitosas,
        fecha_inicio=piloto.fecha_inicio,
        fecha_fin=piloto.fecha_fin,
        creado_en=piloto.creado_en,
        producto_nombre=piloto.producto.nombre if piloto.producto else None,
        producto_foto=piloto.producto.foto_principal if piloto.producto else None,
    )


@router.patch("/{piloto_id}/pausar", response_model=PilotoAutomaticoRespuesta)
def pausar_piloto(
    piloto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Pausa un piloto automático (desactiva y elimina jobs programados).
    """
    piloto = db.query(PilotoAutomatico).filter(PilotoAutomatico.id == piloto_id).first()

    if not piloto:
        raise HTTPException(status_code=404, detail="Piloto no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and piloto.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    piloto.activo = False
    db.commit()
    db.refresh(piloto)

    # Remove scheduled jobs
    piloto_service.remove_piloto_jobs(piloto_id, scheduler)

    logger.info(f"Piloto {piloto_id} pausado")

    return PilotoAutomaticoRespuesta(
        id=piloto.id,
        negocio_id=piloto.negocio_id,
        producto_id=piloto.producto_id,
        semanas=piloto.semanas,
        slots_config=piloto.slots_config,
        modo_revision=piloto.modo_revision.value,
        activo=piloto.activo,
        semana_actual=piloto.semana_actual,
        total_publicaciones=piloto.total_publicaciones,
        publicaciones_generadas=piloto.publicaciones_generadas,
        publicaciones_exitosas=piloto.publicaciones_exitosas,
        fecha_inicio=piloto.fecha_inicio,
        fecha_fin=piloto.fecha_fin,
        creado_en=piloto.creado_en,
    )


@router.patch("/{piloto_id}/reactivar", response_model=PilotoAutomaticoRespuesta)
def reactivar_piloto(
    piloto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Reactiva un piloto automático pausado (re-programa jobs).
    """
    piloto = db.query(PilotoAutomatico).filter(PilotoAutomatico.id == piloto_id).first()

    if not piloto:
        raise HTTPException(status_code=404, detail="Piloto no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and piloto.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    piloto.activo = True
    db.commit()
    db.refresh(piloto)

    # Re-schedule jobs
    piloto_service.schedule_piloto_jobs(piloto, scheduler)

    logger.info(f"Piloto {piloto_id} reactivado")

    return PilotoAutomaticoRespuesta(
        id=piloto.id,
        negocio_id=piloto.negocio_id,
        producto_id=piloto.producto_id,
        semanas=piloto.semanas,
        slots_config=piloto.slots_config,
        modo_revision=piloto.modo_revision.value,
        activo=piloto.activo,
        semana_actual=piloto.semana_actual,
        total_publicaciones=piloto.total_publicaciones,
        publicaciones_generadas=piloto.publicaciones_generadas,
        publicaciones_exitosas=piloto.publicaciones_exitosas,
        fecha_inicio=piloto.fecha_inicio,
        fecha_fin=piloto.fecha_fin,
        creado_en=piloto.creado_en,
    )


@router.delete("/{piloto_id}")
def eliminar_piloto(
    piloto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina un piloto automático (desactiva y elimina jobs).
    """
    piloto = db.query(PilotoAutomatico).filter(PilotoAutomatico.id == piloto_id).first()

    if not piloto:
        raise HTTPException(status_code=404, detail="Piloto no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and piloto.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    # Remove scheduled jobs
    piloto_service.remove_piloto_jobs(piloto_id, scheduler)

    # Delete from DB
    db.delete(piloto)
    db.commit()

    logger.info(f"Piloto {piloto_id} eliminado")

    return {"mensaje": "Piloto eliminado correctamente"}
