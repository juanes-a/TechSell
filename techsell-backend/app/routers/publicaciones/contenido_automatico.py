import logging
import json
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.database import get_db
from app.dependencies import get_current_user
from app.models.publicaciones.contenido_automatico import ContenidoAutomatico, EstadoContenido, TipoContenido, FormatoContenido
from app.models.catalogo.producto import Producto
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.publicaciones.contenido_automatico import (
    GenerarPromptRequest,
    GenerarPromptResponse,
    ContenidoAutomaticoCreate,
    ContenidoAutomaticoRespuesta,
    EstadoResponse,
    PublicarContenidoRequest,
)
from app.services.ia import grok_service
import asyncio

def _run_async_task(coro_func, *args, **kwargs):
    """Helper to run async functions in FastAPI BackgroundTasks"""
    asyncio.run(coro_func(*args, **kwargs))

logger = logging.getLogger("contenido_automatico")
router = APIRouter(prefix="/api/v1/contenido-automatico", tags=["Contenido Automático"])


@router.post("/generar-prompt", response_model=GenerarPromptResponse)
async def generar_prompt(
    request: GenerarPromptRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):

    """
    Genera un prompt técnico optimizado a partir de la idea del usuario.
    """
    # Fetch product with ownership check in query
    q = db.query(Producto).filter(Producto.id == request.producto_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    producto = q.first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    # Build product dict
    producto_dict = {
        "nombre": producto.nombre,
        "marca": producto.marca or "",
        "modelo": producto.modelo or "",
        "precio": str(producto.precio),
        "descripcion_tecnica": producto.descripcion_tecnica or "",
    }

    # Generate prompt
    prompt_generado = grok_service.generate_prompt(
        request.idea_usuario,
        producto_dict,
        request.modo
    )

    return {"prompt_generado": prompt_generado}


async def _ejecutar_generacion(contenido_id: int, db: Session):
    """
    Background task que ejecuta la generación de contenido.
    """
    try:
        contenido = db.query(ContenidoAutomatico).filter(
            ContenidoAutomatico.id == contenido_id
        ).first()

        if not contenido:
            logger.error(f"Contenido {contenido_id} no encontrado")
            return

        logger.info(f"Iniciando generación para contenido {contenido_id}, tipo: {contenido.tipo.value}")

        # Generate content
        if contenido.tipo.value == "imagen":
            resultado_url, costo_usd = await grok_service.generate_image(
                contenido.prompt_generado,
                contenido.imagen_base_url,
                negocio_id=contenido.negocio_id,
                producto_id=contenido.producto_id,
            )
        else:  # video
            resultado_url, costo_usd = await grok_service.generate_video(
                contenido.prompt_generado,
                contenido.imagen_base_url,
                contenido.duracion_video or 5,
                negocio_id=contenido.negocio_id,
                producto_id=contenido.producto_id,
            )

        # Update record
        contenido.resultado_url = resultado_url
        contenido.costo_usd = costo_usd
        contenido.estado = EstadoContenido.listo
        db.commit()

        logger.info(f"Generación exitosa para contenido {contenido_id}: {resultado_url} (costo: ${costo_usd:.6f} USD)")

    except Exception as e:
        logger.error(f"Error en generación de contenido {contenido_id}: {e}")
        contenido = db.query(ContenidoAutomatico).filter(
            ContenidoAutomatico.id == contenido_id
        ).first()
        if contenido:
            contenido.estado = EstadoContenido.error
            contenido.error_mensaje = str(e)[:500]
            db.commit()


@router.post("/generar", response_model=ContenidoAutomaticoRespuesta)
def generar_contenido(
    data: ContenidoAutomaticoCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Crea un registro de contenido y ejecuta la generación en background.
    Retorna inmediatamente con estado="generando".
    """
    logger.info(f"📥 Backend received /generar request: {data.model_dump()}")

    # Verify product ownership in query
    q = db.query(Producto).filter(Producto.id == data.producto_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    producto = q.first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    # Create record
    negocio_id = current_user.id if current_user.rol != RolUsuario.superadmin else producto.negocio_id

    # Map tipo string to enum
    from app.models.publicaciones.contenido_automatico import TipoContenido, FormatoContenido
    tipo_enum = TipoContenido.imagen if data.tipo == "imagen" else TipoContenido.video
    formato_enum = FormatoContenido[data.formato]

    contenido = ContenidoAutomatico(
        negocio_id=negocio_id,
        producto_id=data.producto_id,
        imagen_base_url=data.imagen_base_url,
        idea_usuario=data.idea_usuario,
        prompt_generado=data.prompt_generado,
        tipo=tipo_enum,
        estilo=data.modo,  # Map modo -> estilo (for DB compatibility)
        formato=formato_enum,
        tipo_publicacion=data.tipo_publicacion,
        duracion_video=data.duracion_video,
        dias_semana=data.dias_semana,
        hora_publicacion=data.hora_publicacion,
        plataformas=data.plataformas,
        auto_publicar=data.auto_publicar,
        estado=EstadoContenido.generando,
    )

    db.add(contenido)
    db.commit()
    db.refresh(contenido)

    logger.info(f"Contenido {contenido.id} creado, iniciando generación en background")

    # Start background generation
    background_tasks.add_task(_run_async_task, _ejecutar_generacion, contenido.id, db)

    return ContenidoAutomaticoRespuesta.from_orm(contenido)


@router.get("/{contenido_id}/estado", response_model=EstadoResponse)
def obtener_estado(
    contenido_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Obtiene el estado actual de la generación.
    El frontend hace polling cada 3 segundos.
    """
    contenido = db.query(ContenidoAutomatico).filter(
        ContenidoAutomatico.id == contenido_id
    ).first()

    if not contenido:
        raise HTTPException(status_code=404, detail="Contenido no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and contenido.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    return {
        "id": contenido.id,
        "estado": contenido.estado,
        "resultado_url": contenido.resultado_url,
        "error_mensaje": contenido.error_mensaje,
    }


@router.get("/", response_model=List[ContenidoAutomaticoRespuesta])
def listar_contenido(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista todo el contenido automático del negocio actual.
    """
    q = db.query(ContenidoAutomatico).options(joinedload(ContenidoAutomatico.producto))

    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(ContenidoAutomatico.negocio_id == current_user.id)

    contenidos = q.order_by(ContenidoAutomatico.creado_en.desc()).all()
    return [ContenidoAutomaticoRespuesta.from_orm(c) for c in contenidos]


@router.post("/{contenido_id}/aprobar", response_model=ContenidoAutomaticoRespuesta)
def aprobar_contenido(
    contenido_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Aprueba el contenido generado.
    Si auto_publicar=True, debería triggear la publicación inmediata.
    """
    contenido = db.query(ContenidoAutomatico).filter(
        ContenidoAutomatico.id == contenido_id
    ).first()

    if not contenido:
        raise HTTPException(status_code=404, detail="Contenido no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and contenido.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    if contenido.estado != EstadoContenido.listo:
        raise HTTPException(status_code=400, detail="El contenido debe estar en estado 'listo'")

    contenido.estado = EstadoContenido.aprobado
    db.commit()
    db.refresh(contenido)

    # TODO: If auto_publicar == True, trigger publication
    if contenido.auto_publicar:
        logger.info(f"TODO: Auto-publicar contenido {contenido_id}")
        # This would integrate with Meta API or store as scheduled publication

    return ContenidoAutomaticoRespuesta.from_orm(contenido)


@router.get("/para-publicar", response_model=List[ContenidoAutomaticoRespuesta])
def listar_para_publicar(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Lista contenido listo para publicar (estados: listo, publicado, error).
    Para usar en el tab "Contenido IA" de Publicaciones.
    """
    q = db.query(ContenidoAutomatico).options(joinedload(ContenidoAutomatico.producto))

    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(ContenidoAutomatico.negocio_id == current_user.id)

    # Filter by relevant estados
    q = q.filter(ContenidoAutomatico.estado.in_([
        EstadoContenido.listo,
        EstadoContenido.publicado,
        EstadoContenido.error
    ]))

    contenidos = q.order_by(ContenidoAutomatico.creado_en.desc()).all()
    return [ContenidoAutomaticoRespuesta.from_orm(c) for c in contenidos]


@router.post("/{contenido_id}/publicar")
def publicar_contenido(
    contenido_id: int,
    request: PublicarContenidoRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Publica un contenido en Meta (Facebook/Instagram).
    Crea registros en la tabla publicaciones.
    """
    from app.models.publicaciones.publicacion import Publicacion
    from app.models.canales.meta_config import MetaConfig
    from app.services.canales import meta_service

    contenido = db.query(ContenidoAutomatico).filter(
        ContenidoAutomatico.id == contenido_id
    ).first()

    if not contenido:
        raise HTTPException(status_code=404, detail="Contenido no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and contenido.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    if contenido.estado not in [EstadoContenido.listo, EstadoContenido.aprobado]:
        raise HTTPException(status_code=400, detail="El contenido debe estar listo o aprobado")

    # Get Meta config
    meta_config = db.query(MetaConfig).filter(MetaConfig.negocio_id == contenido.negocio_id).first()
    if not meta_config:
        raise HTTPException(status_code=400, detail="No hay configuración de Meta para este negocio")

    results = []

    for plataforma in request.plataformas:
        try:
            # Only images are supported for now
            if contenido.tipo != TipoContenido.imagen:
                logger.warning(f"Videos not supported yet, skipping plataforma {plataforma}")
                continue

            # Post to Meta
            if plataforma.lower() == "facebook":
                meta_post_id = meta_service.publicar_en_facebook(
                    meta_config.page_id,
                    meta_config.page_access_token,
                    contenido.resultado_url,
                    contenido.prompt_generado
                )
            elif plataforma.lower() == "instagram":
                if contenido.tipo_publicacion == "story":
                    meta_post_id = meta_service.publicar_story_instagram(
                        contenido.resultado_url,
                        meta_config.ig_user_id,
                        meta_config.ig_access_token
                    )
                elif contenido.tipo_publicacion == "reel":
                    meta_post_id = meta_service.publicar_reel_instagram(
                        contenido.prompt_generado,
                        contenido.resultado_url,
                        meta_config.ig_user_id,
                        meta_config.ig_access_token
                    )
                else:
                    meta_post_id = meta_service.publicar_instagram(
                        contenido.prompt_generado,
                        contenido.resultado_url,
                        meta_config.ig_user_id,
                        meta_config.ig_access_token
                    )
            else:
                continue

            # Create publicacion record
            publicacion = Publicacion(
                negocio_id=contenido.negocio_id,
                producto_id=contenido.producto_id,
                plataforma=plataforma.lower(),
                formato=contenido.formato.value,
                tipo_publicacion=contenido.tipo_publicacion,
                texto_generado=contenido.prompt_generado,
                imagen_url=contenido.resultado_url,
                meta_post_id=meta_post_id,
                estado="publicado"
            )
            db.add(publicacion)

            results.append({
                "plataforma": plataforma,
                "meta_post_id": meta_post_id,
                "ok": True
            })

            logger.info(f"Publicado contenido {contenido_id} en {plataforma}: {meta_post_id}")

        except Exception as e:
            logger.error(f"Error publicando en {plataforma}: {e}")
            results.append({
                "plataforma": plataforma,
                "ok": False,
                "error": str(e)
            })

    # Update contenido estado
    if any(r["ok"] for r in results):
        contenido.estado = EstadoContenido.publicado
        db.commit()

    return {"ok": True, "results": results}


@router.delete("/{contenido_id}")
def eliminar_contenido(
    contenido_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    Elimina un contenido automático.
    """
    contenido = db.query(ContenidoAutomatico).filter(
        ContenidoAutomatico.id == contenido_id
    ).first()

    if not contenido:
        raise HTTPException(status_code=404, detail="Contenido no encontrado")

    # Verify ownership
    if current_user.rol != RolUsuario.superadmin and contenido.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    db.delete(contenido)
    db.commit()

    return {"mensaje": "Contenido eliminado correctamente"}
