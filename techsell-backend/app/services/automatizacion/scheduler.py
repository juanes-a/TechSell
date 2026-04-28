import logging
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta, timezone

from app.database import SessionLocal
from app.models.publicaciones.publicacion import Publicacion, EstadoPublicacion, PlataformaPublicacion
from app.services.ia.ai_service import ai_service


logger = logging.getLogger("scheduler")


def republicar_publicaciones_antiguas():
    """Busca publicaciones con más de 7 días y las re-publica con texto variado."""
    ahora = datetime.now(timezone.utc)
    logger.info("Ejecutando job 'republicar_antiguas' — %s", ahora.strftime("%Y-%m-%d %H:%M:%S UTC"))

    db = SessionLocal()
    try:
        limite = ahora - timedelta(days=7)

        publicaciones = (
            db.query(Publicacion)
            .filter(
                Publicacion.estado == EstadoPublicacion.publicado,
                Publicacion.publicado_en <= limite,
            )
            .all()
        )

        logger.info("Publicaciones con más de 7 días encontradas: %d", len(publicaciones))

        for pub in publicaciones:
            logger.info(
                "  → Variando publicación id=%d (producto_id=%d, plataforma=%s, publicado_en=%s)",
                pub.id,
                pub.producto_id,
                pub.plataforma.value,
                pub.publicado_en,
            )
            nuevo_texto = ai_service.variar_texto(pub.texto_generado)
            nueva_pub = Publicacion(
                negocio_id=pub.negocio_id,
                producto_id=pub.producto_id,
                plataforma=pub.plataforma,
                texto_generado=nuevo_texto,
                estado=EstadoPublicacion.publicado,
                publicado_en=ahora,
            )
            db.add(nueva_pub)

        db.commit()
        logger.info("Job completado — %d publicaciones re-publicadas.", len(publicaciones))
    except Exception as e:
        db.rollback()
        logger.exception("Error en job 'republicar_antiguas': %s", e)
    finally:
        db.close()


def publicar_publicacion_programada(publicacion_id: int):
    """Job scheduled when a manual 'programada' publicacion reaches its publish time."""
    logger.info("Publicando publicacion programada id=%d", publicacion_id)
    db = SessionLocal()
    try:
        from app.models.canales.meta_config import MetaConfig
        from app.models.catalogo.foto_producto import FotoProducto
        from app.services.canales import meta_service

        pub = db.query(Publicacion).filter(Publicacion.id == publicacion_id).first()
        if not pub:
            logger.error("publicar_programada: Publicacion %d no encontrada", publicacion_id)
            return

        if pub.estado == EstadoPublicacion.publicado:
            logger.info("publicar_programada: ya publicado %d", publicacion_id)
            return

        meta_config = db.query(MetaConfig).filter(MetaConfig.negocio_id == pub.negocio_id).first()
        if not meta_config:
            logger.error("publicar_programada: no hay MetaConfig para negocio %d", pub.negocio_id)
            return

        # Use grok image if available, else product photo
        imagen_url = pub.imagen_url
        if not imagen_url:
            foto = db.query(FotoProducto).filter(
                FotoProducto.producto_id == pub.producto_id
            ).first()
            imagen_url = foto.url_cloudinary if foto else None

        texto = pub.texto_generado or ""
        meta_post_id = None

        try:
            if pub.plataforma == PlataformaPublicacion.facebook:
                if meta_config.page_id and meta_config.page_access_token:
                    meta_post_id = meta_service.publicar_en_facebook(
                        texto, meta_config.page_id, meta_config.page_access_token, imagen_url
                    )
            else:  # instagram
                if imagen_url and meta_config.ig_user_id and meta_config.ig_access_token:
                    meta_post_id = meta_service.publicar_instagram(
                        texto, imagen_url, meta_config.ig_user_id, meta_config.ig_access_token
                    )
        except Exception as e:
            logger.error("publicar_programada: error al publicar en Meta: %s", e)
            return

        if meta_post_id:
            pub.estado      = EstadoPublicacion.publicado
            pub.meta_post_id = meta_post_id
            pub.publicado_en = datetime.now(timezone.utc)
            db.commit()
            logger.info("publicar_programada: publicacion %d publicada OK → %s", publicacion_id, meta_post_id)
        else:
            logger.warning("publicar_programada: no se obtuvo post_id para publicacion %d", publicacion_id)
    except Exception as e:
        db.rollback()
        logger.exception("publicar_programada: error inesperado: %s", e)
    finally:
        db.close()


from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from app.config import settings

scheduler = BackgroundScheduler(
    jobstores={'default': SQLAlchemyJobStore(url=settings.database_url)},
    timezone="America/Bogota"
)
scheduler.add_job(
    republicar_publicaciones_antiguas,
    trigger="interval",
    hours=24,
    id="republicar_antiguas",
    replace_existing=True,
)
