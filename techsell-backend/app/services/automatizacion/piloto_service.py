import logging
import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models.publicaciones.piloto_automatico import PilotoAutomatico, ModoRevision
from app.models.publicaciones.contenido_automatico import ContenidoAutomatico, EstadoContenido, TipoContenido, FormatoContenido
from app.models.publicaciones.publicacion import Publicacion, EstadoPublicacion, PlataformaPublicacion
from app.models.catalogo.producto import Producto
from app.services.ia import grok_service
from app.services.sistema.notificaciones import notificar_negocio
from app.database import SessionLocal

logger = logging.getLogger("piloto_service")


def calculate_next_day(dia: str, hora: str, week_offset: int, fecha_inicio: datetime) -> datetime:
    """
    Calculate the next occurrence of a given day and hour.

    Args:
        dia: Day name in Spanish (lunes, martes, etc.)
        hora: Time string "HH:MM"
        week_offset: Week number (0, 1, 2, ...)
        fecha_inicio: Start date of the piloto

    Returns:
        datetime object for the next occurrence
    """
    dias_map = {
        "lunes": 0,
        "martes": 1,
        "miercoles": 2,
        "jueves": 3,
        "viernes": 4,
        "sabado": 5,
        "domingo": 6,
    }

    target_weekday = dias_map.get(dia.lower())
    if target_weekday is None:
        raise ValueError(f"Invalid day: {dia}")

    # Parse hour
    hour, minute = map(int, hora.split(":"))

    # Start from fecha_inicio
    current = fecha_inicio.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # Find next occurrence of target weekday
    days_ahead = target_weekday - current.weekday()
    if days_ahead < 0:  # Target day already passed this week
        days_ahead += 7

    next_occurrence = current + timedelta(days=days_ahead)

    # Add week offset
    next_occurrence += timedelta(weeks=week_offset)

    return next_occurrence


def ejecutar_slot(piloto_id: int, slot_data: dict, week: int):
    """
    Execute a single slot: generate content, update Publicacion records,
    and optionally publish to Meta.
    """
    import asyncio
    asyncio.run(_ejecutar_slot_async(piloto_id, slot_data, week))

async def _ejecutar_slot_async(piloto_id: int, slot_data: dict, week: int):
    db = SessionLocal()
    try:
        piloto = db.query(PilotoAutomatico).filter(PilotoAutomatico.id == piloto_id).first()
        if not piloto or not piloto.activo:
            logger.info(f"Piloto {piloto_id} not found or inactive, skipping slot")
            return

        producto = db.query(Producto).filter(Producto.id == piloto.producto_id).first()
        if not producto:
            logger.error(f"Producto {piloto.producto_id} not found for piloto {piloto_id}")
            return

        logger.info(f"Ejecutando slot para piloto {piloto_id}, week {week}, día {slot_data['dia']} {slot_data['hora']}")

        # Use first photo or a default
        imagen_base_url = ""
        if producto.fotos and len(producto.fotos) > 0:
            imagen_base_url = producto.fotos[0].url_cloudinary
        elif producto.foto_principal:
            imagen_base_url = producto.foto_principal
        else:
            logger.error(f"Producto {producto.id} has no photos, skipping")
            return

        # Build producto dict
        producto_dict = {
            "nombre": producto.nombre,
            "marca":  producto.marca or "",
            "modelo": producto.modelo or "",
            "precio": str(producto.precio),
            "descripcion_tecnica": producto.descripcion_tecnica or "",
        }

        # Generate prompt and image
        idea_base = f"Publicación automática {slot_data['modo']} para {producto.nombre}"
        prompt_generado = grok_service.generate_prompt(idea_base, producto_dict, slot_data['modo'])
        logger.info(f"Prompt generado: {prompt_generado[:100]}...")

        if slot_data['tipo'] == "imagen":
            resultado_url, costo_usd = await grok_service.generate_image(
                prompt_generado, imagen_base_url,
                negocio_id=piloto.negocio_id,
                producto_id=producto.id,
            )
        else:
            resultado_url, costo_usd = await grok_service.generate_video(
                prompt_generado, imagen_base_url, 5,
                negocio_id=piloto.negocio_id,
                producto_id=producto.id,
            )

        logger.info(f"Contenido generado: {resultado_url}, costo: ${costo_usd:.6f}")

        # Generate AI post text for each platform in the slot
        from app.services.ia.ai_service import ai_service as _ai
        slot_plataformas = slot_data.get("plataformas", ["facebook"])

        for plat_str in slot_plataformas:
            slot_key = f"piloto_{piloto_id}_week{week}_{slot_data['dia']}_{slot_data['hora']}_{plat_str}"
            pub = db.query(Publicacion).filter(
                Publicacion.piloto_slot_key == slot_key
            ).first()

            if not pub:
                # Fallback: create if missing (edge case after re-activation)
                try:
                    plat_enum = PlataformaPublicacion[plat_str]
                except KeyError:
                    plat_enum = PlataformaPublicacion.facebook
                pub = Publicacion(
                    negocio_id=piloto.negocio_id,
                    producto_id=producto.id,
                    plataforma=plat_enum,
                    piloto_id=piloto_id,
                    piloto_slot_key=slot_key,
                    auto_publicar=(piloto.modo_revision == ModoRevision.automatico),
                )
                db.add(pub)

            # Generate AI post text
            texto = _ai.generar_publicacion(
                {
                    "nombre":   producto.nombre,
                    "categoria": producto.categoria_obj.nombre if producto.categoria_obj else "Sin categoría",
                    "marca":    producto.marca or "",
                    "modelo":   producto.modelo or "",
                    "precio":   float(producto.precio),
                    "precio_negociable": producto.precio_negociable,
                    "descripcion_tecnica": producto.descripcion_tecnica or "",
                },
                plat_str,
            )

            pub.imagen_url     = resultado_url
            pub.texto_generado = texto
            pub.costo_usd      = costo_usd

            if piloto.modo_revision == ModoRevision.revisar:
                pub.estado = EstadoPublicacion.lista
            else:
                # auto_publicar: publish to Meta
                from app.models.canales.meta_config import MetaConfig
                from app.services.canales import meta_service as _meta
                meta_config = db.query(MetaConfig).filter(
                    MetaConfig.negocio_id == piloto.negocio_id
                ).first()
                post_id = None
                if meta_config:
                    try:
                        if pub.plataforma == PlataformaPublicacion.facebook:
                            if meta_config.page_id and meta_config.page_access_token:
                                post_id = _meta.publicar_en_facebook(
                                    texto, meta_config.page_id,
                                    meta_config.page_access_token, resultado_url
                                )
                        else:
                            if resultado_url and meta_config.ig_user_id and meta_config.ig_access_token:
                                post_id = _meta.publicar_instagram(
                                    texto, resultado_url,
                                    meta_config.ig_user_id, meta_config.ig_access_token
                                )
                    except Exception as me:
                        logger.error(f"Error publicando en Meta (piloto {piloto_id}): {me}")

                if post_id:
                    pub.estado      = EstadoPublicacion.publicado
                    pub.meta_post_id = post_id
                    pub.publicado_en = datetime.now(timezone.utc)
                    logger.info(f"Publicacion {pub.id} publicada en {plat_str}: {post_id}")
                else:
                    pub.estado = EstadoPublicacion.lista
                    logger.warning(f"Auto-publish fallido para piloto {piloto_id}, slot {slot_key}")

        db.commit()

        # Update piloto stats
        piloto.publicaciones_generadas += 1
        piloto.publicaciones_exitosas += 1
        db.commit()

        # Notify negocio if reviewing
        if piloto.modo_revision == ModoRevision.revisar:
            await notificar_negocio(piloto.negocio_id, {
                "tipo":       "contenido_listo_revision",
                "mensaje":    f"🎨 Tu publicación del Piloto está lista para revisar: {producto.nombre}",
                "producto":   producto.nombre,
                "piloto_id":  piloto_id,
                "publicar_en": slot_data['hora'],
            })
            logger.info(f"Notification sent to negocio {piloto.negocio_id}")

    except Exception as e:
        logger.error(f"Error ejecutando slot piloto {piloto_id}: {e}")
        try:
            if db and piloto:
                piloto.publicaciones_generadas += 1
                db.commit()
        except Exception:
            pass
    finally:
        db.close()



def schedule_piloto_jobs(piloto: PilotoAutomatico, scheduler):
    """
    Schedule all jobs for a piloto automático.

    Args:
        piloto: PilotoAutomatico instance
        scheduler: APScheduler instance
    """
    slots_config = json.loads(piloto.slots_config)

    for week in range(piloto.semanas):
        for slot in slots_config:
            execution_time = calculate_next_day(
                slot['dia'],
                slot['hora'],
                week,
                piloto.fecha_inicio
            )

            # If modo_revision is "revisar", schedule 3 hours before
            if piloto.modo_revision == ModoRevision.revisar:
                generation_time = execution_time - timedelta(hours=3)
            else:
                generation_time = execution_time

            # Only schedule if in the future
            if generation_time > datetime.now(generation_time.tzinfo):
                job_id = f"piloto_{piloto.id}_week{week}_{slot['dia']}_{slot['hora']}"

                scheduler.add_job(
                    ejecutar_slot,
                    'date',
                    run_date=generation_time,
                    args=[piloto.id, slot, week],
                    id=job_id,
                    replace_existing=True
                )

                logger.info(f"Scheduled job {job_id} for {generation_time}")


def remove_piloto_jobs(piloto_id: int, scheduler):
    """
    Remove all scheduled jobs for a piloto.

    Args:
        piloto_id: ID of the PilotoAutomatico
        scheduler: APScheduler instance
    """
    jobs = scheduler.get_jobs()
    removed_count = 0

    for job in jobs:
        if job.id.startswith(f"piloto_{piloto_id}_"):
            job.remove()
            removed_count += 1
            logger.info(f"Removed job {job.id}")

    logger.info(f"Removed {removed_count} jobs for piloto {piloto_id}")
