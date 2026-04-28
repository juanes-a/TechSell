from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from datetime import datetime
import logging
import uuid

logger = logging.getLogger("publicaciones")

from app.database import get_db
from app.dependencies import get_current_user
from app.models.publicaciones.publicacion import Publicacion, PlataformaPublicacion, EstadoPublicacion
from app.models.auth.usuario import Usuario, RolUsuario
from app.models.catalogo.producto import Producto
from app.models.canales.meta_config import MetaConfig
from app.models.publicaciones.contenido_automatico import ContenidoAutomatico
from app.schemas.publicaciones.publicacion import PublicacionCreate, PublicacionDesdeContenidoRequest, PublicacionRespuesta, PublicacionActualizar, GenerarTextoRequest, EditarMediaIARequest
from app.services.canales import meta_service
from app.services.media.cloudinary_service import subir_foto, subir_media
from app.schemas.publicaciones.publicacion import MediaAttachment
from app.services.ia.ai_service import ai_service
from app.services.ia import grok_service

router = APIRouter(prefix="/api/v1/publicaciones", tags=["Publicaciones"])

@router.get("/", response_model=List[PublicacionRespuesta])
def listar_publicaciones(
    tab: Optional[str] = None,
    formato: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Publicacion).options(joinedload(Publicacion.producto))

    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Publicacion.negocio_id == current_user.id)

    if tab == 'publicadas':
        q = q.filter(Publicacion.estado == 'publicado')
    elif tab == 'borradores':
        q = q.filter(Publicacion.estado == 'borrador')
    elif tab == 'programadas':
        q = q.filter(Publicacion.estado.in_(['programada', 'lista']))

    if formato:
        q = q.filter(Publicacion.formato == formato) if hasattr(Publicacion, 'formato') else q

    return q.order_by(Publicacion.creado_en.desc()).all()


@router.post("/desde-contenido")
def crear_desde_contenido(
    request: PublicacionDesdeContenidoRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(ContenidoAutomatico).filter(ContenidoAutomatico.id == request.contenido_automatico_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(ContenidoAutomatico.negocio_id == current_user.id)
    contenido = q.first()
    if not contenido:
        raise HTTPException(status_code=404, detail="Contenido no encontrado")

    plataformas = [request.plataforma] if request.plataforma != 'ambas' else ['facebook', 'instagram']

    # Generar texto comercial (no usar prompt técnico de imagen)
    producto = db.query(Producto).filter(Producto.id == contenido.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    pubs = []
    for plat in plataformas:
        formato_val = contenido.formato.value if hasattr(contenido.formato, 'value') else (contenido.formato or 'post')

        producto_dict = {
            "nombre": producto.nombre,
            "categoria": producto.categoria_obj.nombre if getattr(producto, "categoria_obj", None) else "Sin categoría",
            "marca": producto.marca or "",
            "modelo": producto.modelo or "",
            "precio": float(producto.precio) if producto.precio is not None else 0,
            "precio_negociable": bool(getattr(producto, "precio_negociable", False)),
            "descripcion_tecnica": producto.descripcion_tecnica or "",
        }

        try:
            texto_publicacion = ai_service.generar_publicacion(producto_dict, plat)
        except Exception as e:
            logger.warning(f"No se pudo generar texto IA para {plat}, usando fallback: {e}")
            texto_publicacion = contenido.idea_usuario or contenido.prompt_generado or ""

        pub = Publicacion(
            negocio_id=contenido.negocio_id,
            producto_id=contenido.producto_id,
            plataforma=plat,
            formato=formato_val,
            tipo_publicacion=contenido.tipo_publicacion,
            texto_generado=texto_publicacion,
            imagen_url=contenido.resultado_url,
            estado='lista' if request.publicar_en else 'borrador',
            publicar_en=request.publicar_en,
            auto_publicar=request.auto_publicar,
            contenido_automatico_id=request.contenido_automatico_id
        )
        db.add(pub)
        pubs.append(pub)

    db.commit()
    return [PublicacionRespuesta.from_orm(p) for p in pubs]


@router.post("/{publicacion_id}/publicar")
async def publicar_publicacion(
    publicacion_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    logger.info(f"Publicando publicación {publicacion_id}")
    
    q = db.query(Publicacion).filter(Publicacion.id == publicacion_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Publicacion.negocio_id == current_user.id)
    pub = q.first()

    if not pub:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    plataforma_str = pub.plataforma.value if hasattr(pub.plataforma, 'value') else str(pub.plataforma)
    logger.info(f"Publicación encontrada: {pub.id}, plataforma: {plataforma_str}")
    logger.info(f"Producto: {pub.producto_id}")

    # Determine media to publish
    media_to_publish = []
    if pub.media_attachments:
        media_to_publish = pub.media_attachments
        logger.info(f"Usando adjuntos de medios para publicación: {len(media_to_publish)} items")
    elif pub.imagen_url:
        media_to_publish.append(MediaAttachment(url=pub.imagen_url, media_type="image"))
        logger.info(f"Usando imagen_url: {pub.imagen_url}")
    elif pub.video_url:
        media_to_publish.append(MediaAttachment(url=pub.video_url, media_type="video"))
        logger.info(f"Usando video_url: {pub.video_url}")
    else:
        logger.info(f"Buscando foto principal del producto {pub.producto_id}")
        from app.models.catalogo.foto_producto import FotoProducto
        foto = db.query(FotoProducto).filter(
            FotoProducto.producto_id == pub.producto_id,
            FotoProducto.es_principal == True
        ).first()

        if not foto:
            foto = db.query(FotoProducto).filter(
                FotoProducto.producto_id == pub.producto_id
            ).first()

        if not foto:
            raise HTTPException(status_code=400, detail="El producto no tiene fotos ni imagen generada/adjuntos")

        media_to_publish.append(MediaAttachment(url=foto.url_cloudinary, media_type="image"))
        logger.info(f"Foto principal encontrada: {foto.url_cloudinary}")

    if not media_to_publish:
        raise HTTPException(status_code=400, detail="No se encontró ningún medio para publicar")

    # Check if it's a carousel (more than one media item)
    is_carousel = len(media_to_publish) > 1

    logger.info(f"Llamando a Meta para {'carrusel' if is_carousel else 'publicación simple'}")

    logger.info(f"Validando estado: {pub.estado.value if hasattr(pub.estado, 'value') else pub.estado}")
    if pub.estado.value not in ['borrador', 'lista']:
        logger.warning(f"Estado inválido: {pub.estado.value}")
        raise HTTPException(status_code=400, detail="Esta publicación no se puede publicar")

    meta_config = db.query(MetaConfig).filter(MetaConfig.negocio_id == pub.negocio_id).first()
    logger.info(f"Estado actual: '{pub.estado.value if hasattr(pub.estado, 'value') else pub.estado}', Meta config existe: {meta_config is not None}")
    if not meta_config:
        raise HTTPException(status_code=400, detail="Configuración Meta requerida")

    try:
        formato_str = pub.formato if isinstance(pub.formato, str) else (pub.formato.value if hasattr(pub.formato, 'value') else 'post')

        tipo = getattr(pub, 'tipo_publicacion', 'post')
        
        if pub.plataforma == PlataformaPublicacion.instagram:
            if is_carousel:
                post_id = meta_service.publicar_carousel_instagram(
                    media_to_publish,
                    meta_config.ig_user_id,
                    meta_config.ig_access_token,
                    pub.texto_generado
                )
            elif tipo == 'reel':
                video_url = next((m.url for m in media_to_publish if m.media_type == "video"), None)
                if not video_url:
                    raise HTTPException(status_code=400, detail="No se encontró URL de video para Reel")
                post_id = meta_service.publicar_reel_instagram(
                    pub.texto_generado,
                    video_url,
                    meta_config.ig_user_id,
                    meta_config.ig_access_token
                )
            elif tipo == 'story':
                media_url = next((m.url for m in media_to_publish), None)
                if not media_url:
                    raise HTTPException(status_code=400, detail="No se encontró URL de medio para Story")
                # Instagram stories can be image or video
                if next((m for m in media_to_publish if m.media_type == "video"), None):
                    post_id = meta_service.publicar_story_instagram(
                        media_url,
                        meta_config.ig_user_id,
                        meta_config.ig_access_token
                    )
                else:
                    post_id = meta_service.publicar_instagram_story(
                        pub.texto_generado,
                        media_url,
                        meta_config.ig_user_id,
                        meta_config.ig_access_token
                    )
            else:  # single image post
                image_url = next((m.url for m in media_to_publish if m.media_type == "image"), None)
                if not image_url:
                    raise HTTPException(status_code=400, detail="No se encontró URL de imagen para publicación simple")
                post_id = meta_service.publicar_instagram(
                    pub.texto_generado,
                    image_url,
                    meta_config.ig_user_id,
                    meta_config.ig_access_token
                )
            pub.meta_post_id = post_id
        elif pub.plataforma == PlataformaPublicacion.facebook:
            page_id = meta_config.page_id
            token = meta_config.page_access_token
            texto = pub.texto_generado or ""

            if not page_id or not token:
                raise HTTPException(status_code=400, detail="Configuración de página Facebook no encontrada")

            if is_carousel:
                # Filter for images only for Facebook carousels
                image_attachments = [m for m in media_to_publish if m.media_type == "image"]
                if not image_attachments:
                    raise HTTPException(status_code=400, detail="No se encontraron imágenes para carrusel de Facebook")
                post_id = meta_service.publicar_carousel_facebook(
                    image_attachments,
                    page_id,
                    token,
                    texto
                )
                pub.meta_post_id = post_id
            else:
                tipo = getattr(pub, 'tipo_publicacion', 'post')
                # For single posts, use the first media item. Prioritize video if it's a video type post.
                media_item = next((m for m in media_to_publish if m.media_type == "video" and tipo == "reel"), None) \
                             or next((m for m in media_to_publish), None)
                
                if not media_item:
                    raise HTTPException(status_code=400, detail="No se encontró URL de medio para publicación de Facebook")

                if tipo == 'story':
                    if media_item.media_type != "video":
                        raise HTTPException(status_code=400, detail="Las historias de Facebook deben ser videos")
                    meta_service.publicar_story_facebook(media_item.url, page_id, token)
                elif tipo == 'reel':
                    if media_item.media_type != "video":
                        raise HTTPException(status_code=400, detail="Los Reels de Facebook deben ser videos")
                    meta_service.publicar_reel_facebook(texto, media_item.url, page_id, token)
                else:  # standard post
                    if media_item.media_type == "video":
                        # Facebook regular posts with video are treated as reels
                        meta_service.publicar_reel_facebook(texto, media_item.url, page_id, token)
                    else:  # image post → photos
                        meta_service.publicar_en_facebook(texto, page_id, token, media_item.url)


        pub.estado = EstadoPublicacion.publicado
        pub.publicado_en = datetime.utcnow()
        db.commit()

        logger.info(f"✅ Publicación {publicacion_id} publicada exitosamente")
        return {"success": True, "meta_post_id": pub.meta_post_id}
        
    except Exception as e:
        logger.error(f"❌ Error publicando {publicacion_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error publicando: {str(e)}")


@router.post("/generar-texto")
def generar_texto_publicacion(
    data: GenerarTextoRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Producto).filter(Producto.id == data.producto_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    producto = q.options(joinedload(Producto.fotos)).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    categoria_nombre = producto.categoria_obj.nombre if getattr(producto, "categoria_obj", None) else "Sin categoría"
    producto_dict = {
        "nombre": producto.nombre,
        "categoria": categoria_nombre,
        "marca": producto.marca or "",
        "modelo": producto.modelo or "",
        "precio": float(producto.precio) if producto.precio else 0,
        "precio_negociable": bool(getattr(producto, "precio_negociable", False)),
        "descripcion_tecnica": producto.descripcion_tecnica or "",
    }
    try:
        texto = ai_service.generar_publicacion(producto_dict, data.plataforma)
    except Exception as e:
        logger.warning(f"Error generando texto para producto {data.producto_id}: {e}")
        raise HTTPException(status_code=500, detail="Error generando texto con IA")

    return {"texto": texto}


@router.post("/", response_model=PublicacionRespuesta)
def crear_publicacion_manual(
    data: PublicacionCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Producto).filter(Producto.id == data.producto_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    producto = q.first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    estado = EstadoPublicacion.programada if data.publicar_en else EstadoPublicacion.borrador

    media_attachments_dict = [ma.model_dump() for ma in data.media_attachments or []]

    pub = Publicacion(
        negocio_id=current_user.id,
        producto_id=data.producto_id,
        plataforma=data.plataforma,
        tipo_publicacion=data.tipo_publicacion,
        formato=data.tipo_publicacion,
        texto_generado=data.texto_generado or None,
        imagen_url=data.imagen_url,
        video_url=data.video_url,
        media_attachments=media_attachments_dict,
        estado=estado,
        publicar_en=data.publicar_en,
        auto_publicar=data.auto_publicar,
    )
    db.add(pub)
    db.commit()
    db.refresh(pub)
    logger.info(f"📝 Publicación manual creada ID {pub.id} tipo={data.tipo_publicacion} por negocio {current_user.id}")
    return pub


# Other endpoints
@router.post("/generar/{producto_id}")
async def generar(
    producto_id: int,
    plataforma: str = Query(..., description="facebook|instagram"),
    formato: str = Query("post", description="post|story|story_video"),  # NEW: + story_video
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    # Cargar producto con fotos para poder obtener foto principal
    producto = db.query(Producto).options(joinedload(Producto.fotos)).filter(Producto.id == producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    if current_user.rol != RolUsuario.superadmin and producto.negocio_id != current_user.id:
        raise HTTPException(status_code=403, detail="No autorizado")

    # Obtener foto principal, si existe
    foto_principal_obj = next((f for f in producto.fotos if getattr(f, 'es_principal', False)), None)
    imagen_preview = foto_principal_obj.url_cloudinary if foto_principal_obj is not None else None

    producto_dict = {
        "nombre": producto.nombre,
        "categoria": producto.categoria_obj.nombre if hasattr(producto, 'categoria_obj') and producto.categoria_obj else 'Sin categoría',
        "marca": producto.marca or "",
        "modelo": producto.modelo or "",
        "precio": float(producto.precio) if producto.precio else 0,
        "precio_negociable": getattr(producto, 'precio_negociable', False),
        "descripcion_tecnica": producto.descripcion_tecnica or "",
    }

    try:
        texto_generado = ai_service.generar_publicacion(producto_dict, plataforma)
    except Exception:
        texto_generado = f"¡Oferta! {producto.nombre} desde ${producto.precio}."

    # NEW: Playwright video para story_video (fallback imagen)
    video_url = None
    
    pub = Publicacion(
        negocio_id=current_user.id,
        producto_id=producto_id,
        plataforma=plataforma,
        texto_generado=texto_generado,
        imagen_url=imagen_preview if not video_url else None,
        video_url=video_url,  # NEW
        estado=EstadoPublicacion.borrador,
        formato=formato
    )
    db.add(pub)
    db.commit()
    db.refresh(pub)

    return PublicacionRespuesta.from_orm(pub)


@router.post("/{id}/publicar-ahora")
async def publicar_ahora(
    id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await publicar_publicacion(id, db, current_user)

@router.delete("/{id}")
def eliminar(
    id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user)
):
    q = db.query(Publicacion).filter(Publicacion.id == id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Publicacion.negocio_id == current_user.id)
    pub = q.first()
    if not pub:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    db.delete(pub)
    db.commit()
    
    logger.info(f"🗑️ Eliminada publicación ID {id} por negocio {current_user.id}")
    return {"deleted": True}


@router.put("/{id}", response_model=PublicacionRespuesta)
def actualizar_publicacion(
    id: int,
    datos: PublicacionActualizar,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Publicacion).filter(Publicacion.id == id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Publicacion.negocio_id == current_user.id)
    pub = q.first()
    if not pub:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(pub, campo, valor)

    # If scheduling date is set, promote borrador → programada
    if datos.publicar_en and pub.estado.value == 'borrador':
        pub.estado = EstadoPublicacion.programada

    db.commit()
    db.refresh(pub)
    logger.info(f"✏️ Publicación {id} actualizada por negocio {current_user.id}")
    return pub


@router.post("/{id}/regenerar-texto", response_model=PublicacionRespuesta)
def regenerar_texto(
    id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Publicacion).options(joinedload(Publicacion.producto)).filter(Publicacion.id == id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Publicacion.negocio_id == current_user.id)
    pub = q.first()
    if not pub:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")

    producto = pub.producto
    if not producto:
        raise HTTPException(status_code=400, detail="Publicación sin producto asociado")

    producto_dict = {
        "nombre": producto.nombre,
        "marca": producto.marca or "",
        "modelo": producto.modelo or "",
        "precio": float(producto.precio) if producto.precio else 0,
        "descripcion_tecnica": producto.descripcion_tecnica or "",
    }

    try:
        nuevo_texto = ai_service.variar_texto(pub.texto_generado or "")
    except Exception:
        nuevo_texto = ai_service.generar_publicacion(producto_dict, pub.plataforma.value)

    pub.texto_generado = nuevo_texto
    db.commit()
    db.refresh(pub)
    return pub


_MAX_FILE_SIZE   = 100 * 1024 * 1024   # 100 MB (videos)
_ALLOWED_MEDIA   = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "video/mp4", "video/quicktime", "video/webm",
}


@router.post("/upload-imagen")
async def upload_multiple_media(
    archivos: List[UploadFile] = File(...),
    current_user: Usuario = Depends(get_current_user),
):
    uploaded_media = []
    for archivo in archivos:
        if archivo.content_type not in _ALLOWED_MEDIA:
            raise HTTPException(
                status_code=400,
                detail=f"Tipo no permitido: {archivo.content_type}. Acepta JPEG, PNG, WebP, GIF, MP4, MOV, WebM.",
            )
        contenido = await archivo.read()
        if len(contenido) > _MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="El archivo supera el límite de 100 MB.")
        # Nombre generado — no se usa filename del cliente
        nombre = f"pub_{current_user.id}_{uuid.uuid4().hex[:12]}"
        try:
            url = subir_media(contenido, nombre, archivo.content_type, negocio_id=current_user.id)
            media_type = "video" if archivo.content_type.startswith("video/") else "image"
            uploaded_media.append(MediaAttachment(url=url, media_type=media_type))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error subiendo archivo: {str(e)}")
    return uploaded_media


async def upload_imagen(
    archivo: UploadFile = File(...),
    current_user: Usuario = Depends(get_current_user),
):
    contenido = await archivo.read()
    nombre = f"pub_{current_user.id}_{uuid.uuid4().hex[:8]}"
    try:
        url = subir_foto(contenido, nombre, negocio_id=current_user.id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error subiendo imagen: {str(e)}")
    return {"url": url}


@router.post("/editar-media-ia", response_model=MediaAttachment)
async def editar_media_con_ia(
    data: EditarMediaIARequest,
    current_user: Usuario = Depends(get_current_user),
):
    if not data.image_url:
        raise HTTPException(status_code=400, detail="Se requiere image_url")
    if not data.prompt or not data.prompt.strip():
        raise HTTPException(status_code=400, detail="Escribe una instruccion para editar la imagen")

    formato = (data.formato or "post").strip().lower()
    if formato not in {"post", "story", "reel"}:
        formato = "post"

    try:
        edited_url, _ = await grok_service.generate_image(
            data.prompt.strip(),
            data.image_url,
            "story" if formato in {"story", "reel"} else "post",
            negocio_id=current_user.id,
            producto_id=data.producto_id,
        )
    except Exception as e:
        logger.error("Error editando media con IA: %s", e)
        raise HTTPException(status_code=500, detail=f"No se pudo editar la imagen: {str(e)}")

    return MediaAttachment(url=edited_url, media_type="image")
