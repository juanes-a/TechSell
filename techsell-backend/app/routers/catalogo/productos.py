import json
import logging
import uuid
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from sqlalchemy.orm import Session, joinedload
from typing import List

from app.database import get_db
from app.dependencies import get_current_user
from app.models.catalogo.producto import Producto
from app.models.auth.usuario import Usuario, RolUsuario
from app.models.publicaciones.publicacion import Publicacion, EstadoPublicacion, PlataformaPublicacion
from app.schemas.catalogo.producto import ProductoCrear, ProductoActualizar, ProductoRespuesta
from app.schemas.publicaciones.publicacion import GenerarContenidoProductoRequest, PublicacionRespuesta
from app.models.catalogo.foto_producto import FotoProducto
from app.services.media.cloudinary_service import subir_foto
from app.services.ia.ai_service import ai_service
from app.services.ia import grok_service

logger = logging.getLogger("productos")
router = APIRouter(prefix="/api/v1/productos", tags=["Productos"])


_MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10 MB
_ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _validar_imagen(archivo: UploadFile, contenido: bytes) -> None:
    """Valida MIME type y tamaño de un archivo de imagen. Lanza 400 si no pasa."""
    if archivo.content_type not in _ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Tipo de archivo no permitido: {archivo.content_type}. Usa JPEG, PNG, WebP o GIF.",
        )
    if len(contenido) > _MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"El archivo supera el tamaño máximo permitido de {_MAX_IMAGE_SIZE // (1024 * 1024)} MB.",
        )


def _foto_principal(producto: Producto) -> str | None:
    if not producto.fotos:
        return None
    principal = next((foto for foto in producto.fotos if getattr(foto, "es_principal", False)), None)
    return principal.url_cloudinary if principal else producto.fotos[0].url_cloudinary


def _plataforma_por_formato(formato: str) -> PlataformaPublicacion:
    if formato == "post":
        return PlataformaPublicacion.facebook
    return PlataformaPublicacion.instagram


def _extraer_json(texto: str) -> dict | None:
    if not texto:
        return None
    limpio = texto.strip()
    if "```" in limpio:
        partes = limpio.split("```")
        for parte in partes:
            parte = parte.replace("json", "").strip()
            if parte.startswith("{") and parte.endswith("}"):
                limpio = parte
                break
    try:
        return json.loads(limpio)
    except Exception:
        return None


def _plan_fallback(fotos: list, formato: str) -> dict:
    total = len(fotos)
    if formato == "post":
        selected = list(range(min(total, 3)))
        return {
            "hero_index": 0,
            "use_carousel": total >= 3,
            "selected_indices": selected,
            "visual_goal": "Producto limpio, protagonista y centrado en venta",
            "image_edits": [
                {
                    "index": idx,
                    "prompt": (
                        "Remove distracting background elements, improve lighting, keep product realistic, "
                        "commercial product photography, attention focused on the product"
                    ),
                }
                for idx in selected
            ],
        }
    if formato == "story":
        return {
            "hero_index": 0,
            "use_carousel": False,
            "selected_indices": [0],
            "visual_goal": "Formato vertical, limpio y llamativo para story",
            "image_edits": [
                {
                    "index": 0,
                    "prompt": (
                        "Create a vertical story-ready ad, remove clutter, make the product the center of attention, "
                        "strong contrast, clean commercial background"
                    ),
                }
            ],
        }
    return {
        "hero_index": 0,
        "use_carousel": False,
        "selected_indices": [0],
        "visual_goal": "Storyboard base para reel con enfoque fuerte en el producto",
        "image_edits": [
            {
                "index": 0,
                "prompt": (
                    "Clean premium product shot, remove distractions, highlight the product as hero frame for a short reel"
                ),
            }
        ],
    }


def _plan_contenido_visual(producto: dict, fotos: list, formato: str) -> dict:
    prompt = f"""
You are a senior advertising creative director for consumer tech products.
Analyze the product and its photo set, then decide the best visual strategy for a {formato}.

Product:
- name: {producto['nombre']}
- category: {producto['categoria']}
- brand: {producto['marca']}
- model: {producto['modelo']}
- price_cop: {producto['precio']}
- description: {producto['descripcion_tecnica']}

Photo set count: {len(fotos)}
Photo candidates:
{chr(10).join([f"- index {idx}: photo uploaded for the product" for idx, _ in enumerate(fotos)])}

Return ONLY valid JSON with this structure:
{{
  "hero_index": 0,
  "use_carousel": true,
  "selected_indices": [0,1,2],
  "visual_goal": "short sentence",
  "image_edits": [
    {{"index": 0, "prompt": "edit instruction for this image"}},
    {{"index": 1, "prompt": "edit instruction for this image"}}
  ]
}}

Rules:
- Decide if carousel is better for a post. For story and reel, use only one hero image.
- Prefer the image that best showcases the product clearly as hero.
- Edit prompts must focus attention on the product, remove distractions, improve composition and choose a better background style if needed.
- If a photo background is not ideal, explicitly instruct replacing or simplifying it.
- Keep selected_indices short: max 3 for post, 1 for story, 1 for reel.
"""
    try:
        plan = _extraer_json(ai_service.completar_simple(prompt))
        if not plan:
            return _plan_fallback(fotos, formato)
        return plan
    except Exception as exc:
        logger.warning("No se pudo generar plan visual para %s: %s", formato, exc)
        return _plan_fallback(fotos, formato)


async def _render_assets_desde_plan(
    fotos: list,
    formato: str,
    plan: dict,
    negocio_id: int | None,
    producto_id: int,
) -> tuple:
    selected_indices = plan.get("selected_indices") or [plan.get("hero_index", 0)]
    selected_indices = [idx for idx in selected_indices if isinstance(idx, int) and 0 <= idx < len(fotos)]
    if not selected_indices:
        selected_indices = [0]

    edits_by_index = {
        item.get("index"): item.get("prompt")
        for item in (plan.get("image_edits") or [])
        if isinstance(item, dict) and isinstance(item.get("index"), int)
    }

    attachments = []
    hero_url = None
    target_indices = selected_indices if (formato == "post" and plan.get("use_carousel")) else [selected_indices[0]]

    for idx in target_indices:
        foto = fotos[idx]
        edit_prompt = edits_by_index.get(idx) or _plan_fallback(fotos, formato)["image_edits"][0]["prompt"]
        try:
            generated_url, _ = await grok_service.generate_image(
                edit_prompt,
                foto.url_cloudinary,
                "story" if formato in {"story", "reel"} else "post",
                negocio_id=negocio_id,
                producto_id=producto_id,
            )
            final_url = generated_url
        except Exception as exc:
            logger.warning("Fallo editando imagen %s para %s: %s", idx, formato, exc)
            final_url = foto.url_cloudinary

        if hero_url is None:
            hero_url = final_url
        attachments.append({"url": final_url, "media_type": "image"})

    return hero_url, attachments


def _prompt_por_formato(producto: dict, formato: str) -> str:
    base = f"""
Eres un agente creativo de marketing para un negocio de tecnología en Colombia.
Producto:
- Nombre: {producto['nombre']}
- Categoria: {producto['categoria']}
- Marca: {producto['marca']}
- Modelo: {producto['modelo']}
- Precio: ${producto['precio']:,.0f} COP
- Precio negociable: {'Si' if producto['precio_negociable'] else 'No'}
- Descripcion tecnica: {producto['descripcion_tecnica']}

Usa un tono vendedor, claro, humano y listo para revisar por un dueño de negocio.
No digas que eres IA. No agregues explicaciones fuera del borrador.
"""

    if formato == "reel":
        return base + """
Genera un borrador para un REEL.
Incluye:
1. Gancho inicial de una linea.
2. Guion corto en 3 a 5 escenas.
3. Texto principal/caption.
4. Llamado a la accion.
5. 4 hashtags.
"""

    if formato == "story":
        return base + """
Genera un borrador para una STORY vertical.
Incluye:
1. Frase principal corta y potente.
2. 2 o 3 bullets visuales.
3. Llamado a la accion corto.
4. 3 hashtags opcionales.
"""

    return base + """
Genera un borrador para un POST de venta.
Incluye:
1. Titulo llamativo.
2. Beneficios o specs clave en formato facil de leer.
3. Precio destacado.
4. Llamado a la accion.
5. 4 hashtags.
"""


def _fallback_texto(producto: dict, formato: str) -> str:
    precio = f"${producto['precio']:,.0f} COP"
    specs = producto["descripcion_tecnica"] or "Equipo en excelente estado y listo para entrega."
    if formato == "reel":
        return (
            f"Hook: {producto['nombre']} que sí llama la atención.\n"
            f"Escena 1: Toma principal del equipo.\n"
            f"Escena 2: Mostrar {producto['marca']} {producto['modelo']} y detalles clave.\n"
            f"Escena 3: Resaltar precio {precio}.\n"
            f"Caption: {producto['nombre']} disponible. {specs}\n"
            "CTA: Escríbenos para más info.\n"
            "#tecnologia #oferta #reel #negocio"
        )
    if formato == "story":
        return (
            f"{producto['nombre']}\n"
            f"- {producto['marca']} {producto['modelo']}\n"
            f"- {precio}\n"
            f"- {specs}\n"
            "Escríbenos para pedirlo hoy.\n"
            "#story #tecnologia #oferta"
        )
    return (
        f"{producto['nombre']}\n\n"
        f"Precio: {precio}\n"
        f"{specs}\n\n"
        "Disponible para entrega inmediata. Escríbenos para más información.\n"
        "#tecnologia #oferta #venta #producto"
    )


def _query_producto(db: Session, producto_id: int, usuario: Usuario):
    q = db.query(Producto).options(joinedload(Producto.fotos)).filter(Producto.id == producto_id)
    if usuario.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == usuario.id)
    return q.first()


@router.get("/", response_model=List[ProductoRespuesta])
def listar_productos(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Producto).options(joinedload(Producto.fotos))
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    return q.all()


@router.get("/{producto_id}", response_model=ProductoRespuesta)
def obtener_producto(
    producto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    producto = _query_producto(db, producto_id, current_user)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.post("/", response_model=ProductoRespuesta, status_code=201)
async def crear_producto(
    producto: ProductoCrear = Depends(ProductoCrear.as_form),
    archivos: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    negocio_id = current_user.id if current_user.rol != RolUsuario.superadmin else None
    nuevo = Producto(**producto.model_dump(), negocio_id=negocio_id)
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    
    # Subir múltiples fotos si se enviaron
    for i, archivo in enumerate(archivos):
        if not archivo.filename or not archivo.filename.strip():
            continue
            
        contenido = await archivo.read()
        _validar_imagen(archivo, contenido)
        
        nombre_seguro = f"prod_{nuevo.id}_{uuid.uuid4().hex[:12]}"
        url = subir_foto(contenido, nombre_seguro, negocio_id=current_user.id, producto_id=nuevo.id)
        
        es_principal = (i == 0)
        if es_principal:
            db.query(FotoProducto).filter(
                FotoProducto.producto_id == nuevo.id,
                FotoProducto.es_principal == True
            ).update({"es_principal": False})
        
        foto = FotoProducto(
            producto_id=nuevo.id,
            url_cloudinary=url,
            es_principal=es_principal,
            orden=i
        )
        db.add(foto)
    
    db.commit()
    db.refresh(nuevo)
    return nuevo


@router.put("/{producto_id}", response_model=ProductoRespuesta)
def actualizar_producto(
    producto_id: int,
    datos: ProductoActualizar,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    logger.info("PUT /productos/%d — usuario %d", producto_id, current_user.id)
    cambios = datos.model_dump(exclude_unset=True)
    logger.info("Campos a actualizar: %s", list(cambios.keys()))

    producto = _query_producto(db, producto_id, current_user)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    for campo, valor in cambios.items():
        logger.info("  setattr(%s, %r)", campo, valor)
        setattr(producto, campo, valor)

    db.commit()
    db.refresh(producto)
    logger.info("Producto %d actualizado OK", producto_id)
    return producto


@router.delete("/{producto_id}")
def eliminar_producto(
    producto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    producto = _query_producto(db, producto_id, current_user)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    db.delete(producto)
    db.commit()
    return {"mensaje": "Producto eliminado correctamente"}


@router.post("/{producto_id}/generar-contenido", response_model=List[PublicacionRespuesta])
async def generar_contenido_desde_producto(
    producto_id: int,
    request: GenerarContenidoProductoRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    formatos_validos = {"post", "reel", "story"}
    formatos = []
    for formato in request.formatos:
        normalizado = (formato or "").strip().lower()
        if normalizado in formatos_validos and normalizado not in formatos:
            formatos.append(normalizado)

    if not formatos:
        raise HTTPException(status_code=400, detail="Selecciona al menos un tipo de contenido valido")

    producto = _query_producto(db, producto_id, current_user)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    imagen_url = _foto_principal(producto)
    if not imagen_url:
        raise HTTPException(status_code=400, detail="El producto necesita al menos una imagen para generar contenido")

    negocio_id = producto.negocio_id if producto.negocio_id is not None else current_user.id
    producto_dict = {
        "nombre": producto.nombre,
        "categoria": producto.categoria_obj.nombre if getattr(producto, "categoria_obj", None) else "Sin categoria",
        "marca": producto.marca or "",
        "modelo": producto.modelo or "",
        "precio": float(producto.precio) if producto.precio is not None else 0,
        "precio_negociable": bool(getattr(producto, "precio_negociable", False)),
        "descripcion_tecnica": producto.descripcion_tecnica or "",
    }

    borradores = []
    for formato in formatos:
        plan = _plan_contenido_visual(producto_dict, producto.fotos, formato)
        try:
            texto_generado = ai_service.completar_simple(_prompt_por_formato(producto_dict, formato)).strip()
        except Exception as exc:
            logger.warning("No se pudo generar texto IA para %s (%s): %s", formato, producto_id, exc)
            texto_generado = _fallback_texto(producto_dict, formato)

        media_attachments = None
        imagen_borrador = imagen_url
        if formato in {"post", "story", "reel"} and producto.fotos:
            imagen_borrador, attachments = await _render_assets_desde_plan(
                producto.fotos,
                formato,
                plan,
                negocio_id,
                producto.id,
            )
            media_attachments = attachments if (formato == "post" and plan.get("use_carousel") and len(attachments) > 1) else None

        if formato == "reel" and plan.get("visual_goal"):
            texto_generado = f"{texto_generado}\n\nStoryboard visual: {plan['visual_goal']}"

        borrador = Publicacion(
            negocio_id=negocio_id,
            producto_id=producto.id,
            plataforma=_plataforma_por_formato(formato),
            tipo_publicacion=formato,
            formato=formato,
            texto_generado=texto_generado,
            imagen_url=imagen_borrador,
            media_attachments=media_attachments,
            estado=EstadoPublicacion.borrador,
            auto_publicar=False,
        )
        db.add(borrador)
        borradores.append(borrador)

    db.commit()
    for borrador in borradores:
        db.refresh(borrador)

    logger.info(
        "Generados %d borradores para producto %s por usuario %s: %s",
        len(borradores),
        producto_id,
        current_user.id,
        ", ".join(formatos),
    )
    return borradores
