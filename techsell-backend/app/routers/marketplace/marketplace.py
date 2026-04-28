from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import logging
import uuid
import threading
import os
import json
import tempfile

from app.database import get_db
from app.dependencies import get_current_user
from app.models.auth.usuario import Usuario
from app.models.catalogo.producto import Producto
from app.models.marketplace.marketplace import (
    MarketplaceCuenta, MarketplaceCategoria,
    MarketplaceCampo, MarketplacePublicacion,
)
from app.services.ia.ai_service import ai_service
from app.services.auth.encryption_service import encrypt, decrypt

logger = logging.getLogger("marketplace")
router = APIRouter(prefix="/api/v1/marketplace", tags=["Marketplace"])

_jobs: dict = {}

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ── Schemas ────────────────────────────────────────────────────────────────

class PublicarRequest(BaseModel):
    titulo: str
    precio: float
    marca: str = ""
    descripcion: str
    categoria: str
    estado: str
    disponibilidad: str
    entrega: List[str] = []
    etiquetas: List[str] = []
    fotos_urls: List[str] = []
    sku: str = ""
    producto_id: Optional[int] = None
    producto_nombre: str = ""
    foto_url: str = ""
    campos_extra: dict = {}  # {"Modelo": "iPhone XR", ...}


class MejorarRequest(BaseModel):
    producto_id: int
    titulo: str
    descripcion: str = ""
    precio: float
    marca: str = ""


class CookiesRequest(BaseModel):
    cookies_json: str        # raw JSON string from Cookie-Editor
    perfil_nombre: str = ""


class CamposRequest(BaseModel):
    campos: List[dict]       # [{"nombre": "...", "tipo": "...", "opciones": [...], "requerido": bool}]


# ── Helpers ────────────────────────────────────────────────────────────────

def _get_cookies_for_negocio(negocio_id: int, db: Session) -> List[dict]:
    """Returns decrypted cookie list for the given negocio, or raises 400."""
    cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == negocio_id
    ).first()
    if not cuenta or not cuenta.cookies_cifradas:
        raise HTTPException(
            status_code=400,
            detail="No hay cookies de Facebook configuradas. Ve a Marketplace → Cuenta de Facebook."
        )
    raw = decrypt(cuenta.cookies_cifradas)
    return json.loads(raw)


def _ejecutar_bot(job_id: str, datos: PublicarRequest, cookies: List[dict], db_pub_id: int, negocio_id: int):
    from app.database import SessionLocal

    def _update_pub(estado: str, error: str = None):
        db2 = SessionLocal()
        try:
            pub = db2.query(MarketplacePublicacion).filter(MarketplacePublicacion.id == db_pub_id).first()
            if pub:
                pub.estado = estado
                if error:
                    pub.error_msg = error
                db2.commit()
        finally:
            db2.close()

    tmp_cookie_file = None
    try:
        _jobs[job_id] = {"estado": "iniciando", "mensaje": "Iniciando bot de Playwright..."}

        # Write cookies to temp file
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        json.dump(cookies, tmp)
        tmp.close()
        tmp_cookie_file = tmp.name

        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "test_marketplace",
            os.path.join(_BACKEND_DIR, "test_marketplace.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        bot = mod.FacebookMarketplaceBot(cookies_file=tmp_cookie_file)

        _jobs[job_id] = {"estado": "ejecutando", "mensaje": "Completando formulario en Marketplace..."}

        bot.publicar(
            titulo=datos.titulo,
            precio=datos.precio,
            marca=datos.marca,
            descripcion=datos.descripcion,
            fotos_urls=datos.fotos_urls or None,
            sku=datos.sku,
            etiquetas=datos.etiquetas or None,
            categoria=datos.categoria,
            estado=datos.estado,
            disponibilidad=datos.disponibilidad,
            entrega_opciones=datos.entrega or None,
            campos_extra=datos.campos_extra or None,
        )

        _jobs[job_id] = {"estado": "completado", "mensaje": "Publicado exitosamente en Marketplace"}
        _update_pub("publicado")

    except Exception as e:
        logger.error(f"Marketplace bot error: {e}")
        _jobs[job_id] = {"estado": "error", "mensaje": str(e)}
        _update_pub("error", str(e))

    finally:
        if tmp_cookie_file and os.path.exists(tmp_cookie_file):
            os.unlink(tmp_cookie_file)


# ── Cuenta de Facebook ─────────────────────────────────────────────────────

@router.post("/cuenta/cookies")
def guardar_cookies(
    datos: CookiesRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    # Validate JSON
    try:
        parsed = json.loads(datos.cookies_json)
        if not isinstance(parsed, list):
            raise ValueError("Debe ser un array JSON")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    cifradas = encrypt(datos.cookies_json)

    cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == current_user.id
    ).first()

    if cuenta:
        cuenta.cookies_cifradas = cifradas
        cuenta.perfil_nombre = datos.perfil_nombre or cuenta.perfil_nombre
        cuenta.conectado = True
    else:
        cuenta = MarketplaceCuenta(
            negocio_id=current_user.id,
            cookies_cifradas=cifradas,
            perfil_nombre=datos.perfil_nombre,
            conectado=True,
        )
        db.add(cuenta)

    db.commit()
    return {"ok": True, "mensaje": "Cookies guardadas correctamente"}


@router.get("/cuenta")
def obtener_cuenta(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == current_user.id
    ).first()
    if not cuenta:
        return {"conectado": False, "perfil_nombre": None}
    return {
        "conectado": cuenta.conectado and bool(cuenta.cookies_cifradas),
        "perfil_nombre": cuenta.perfil_nombre,
        "actualizado_en": cuenta.actualizado_en,
    }


@router.delete("/cuenta/cookies")
def eliminar_cookies(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == current_user.id
    ).first()
    if cuenta:
        cuenta.cookies_cifradas = None
        cuenta.conectado = False
        db.commit()
    return {"ok": True}


# ── Publicaciones (historial en BD) ────────────────────────────────────────

@router.get("/publicaciones")
def listar_publicaciones(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    pubs = db.query(MarketplacePublicacion).filter(
        MarketplacePublicacion.negocio_id == current_user.id
    ).order_by(MarketplacePublicacion.creado_en.desc()).limit(50).all()
    return [
        {
            "id": p.id,
            "productoNombre": p.producto_nombre,
            "productoPrecio": p.producto_precio,
            "fotoUrl": p.foto_url,
            "estado": p.estado,
            "jobId": p.job_id,
            "error": p.error_msg,
            "fecha": p.creado_en.isoformat() if p.creado_en else None,
        }
        for p in pubs
    ]


# ── Publicar ───────────────────────────────────────────────────────────────

@router.post("/publicar")
def publicar(
    datos: PublicarRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cookies = _get_cookies_for_negocio(current_user.id, db)

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {"estado": "iniciando", "mensaje": "Iniciando..."}

    # Create DB record for historial
    pub = MarketplacePublicacion(
        negocio_id=current_user.id,
        producto_id=datos.producto_id,
        producto_nombre=datos.producto_nombre or datos.titulo,
        producto_precio=datos.precio,
        foto_url=datos.foto_url or (datos.fotos_urls[0] if datos.fotos_urls else None),
        estado="publicando",
        job_id=job_id,
    )
    db.add(pub)
    db.commit()
    db.refresh(pub)

    threading.Thread(
        target=_ejecutar_bot,
        args=(job_id, datos, cookies, pub.id, current_user.id),
        daemon=True,
    ).start()

    return {"job_id": job_id, "publicacion_id": pub.id}


@router.get("/estado/{job_id}")
def estado(
    job_id: str,
    current_user: Usuario = Depends(get_current_user),
):
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return _jobs[job_id]


# ── Eliminar publicación ───────────────────────────────────────────────────

@router.delete("/publicaciones/{publicacion_id}")
def eliminar_publicacion(
    publicacion_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    pub = db.query(MarketplacePublicacion).filter(
        MarketplacePublicacion.id == publicacion_id,
        MarketplacePublicacion.negocio_id == current_user.id,
    ).first()
    if not pub:
        raise HTTPException(status_code=404, detail="Publicación no encontrada")
    db.delete(pub)
    db.commit()
    return {"ok": True}


# ── Categorías dinámicas ───────────────────────────────────────────────────

@router.get("/categorias/{nombre}/campos")
def obtener_campos(
    nombre: str,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cat = db.query(MarketplaceCategoria).filter(
        MarketplaceCategoria.nombre == nombre
    ).first()
    if not cat:
        return {"campos": [], "aprendidos": False}

    campos = db.query(MarketplaceCampo).filter(
        MarketplaceCampo.categoria_id == cat.id
    ).all()
    return {
        "campos": [
            {
                "nombre": c.nombre,
                "tipo": c.tipo,
                "opciones": c.opciones,
                "requerido": c.requerido,
            }
            for c in campos
        ],
        "aprendidos": True,
    }


@router.post("/categorias/{nombre}/campos")
def guardar_campos(
    nombre: str,
    datos: CamposRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cat = db.query(MarketplaceCategoria).filter(
        MarketplaceCategoria.nombre == nombre
    ).first()
    if not cat:
        cat = MarketplaceCategoria(nombre=nombre)
        db.add(cat)
        db.flush()

    # Replace existing fields
    db.query(MarketplaceCampo).filter(MarketplaceCampo.categoria_id == cat.id).delete()

    for c in datos.campos:
        db.add(MarketplaceCampo(
            categoria_id=cat.id,
            nombre=c.get("nombre", ""),
            tipo=c.get("tipo", "text"),
            opciones=c.get("opciones"),
            requerido=bool(c.get("requerido", False)),
        ))

    db.commit()
    return {"ok": True, "categoria": nombre, "campos": len(datos.campos)}


# ── Mejorar con IA ─────────────────────────────────────────────────────────

@router.post("/mejorar-con-ia")
def mejorar_con_ia(
    datos: MejorarRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    producto = db.query(Producto).filter(
        Producto.id == datos.producto_id,
        Producto.negocio_id == current_user.id,
    ).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    prompt = f"""Eres un experto en ventas de tecnología en Colombia para Facebook Marketplace.
Optimiza esta publicación para vender mejor:

Producto: {producto.nombre}
Marca: {producto.marca or 'No especificada'}
Modelo: {producto.modelo or 'No especificado'}
Precio: ${float(producto.precio):,.0f} COP
Descripción técnica: {producto.descripcion_tecnica or 'No especificada'}

Retorna ÚNICAMENTE un JSON válido con esta estructura exacta:
{{
  "titulo": "título atractivo máximo 80 caracteres",
  "descripcion": "descripción con emojis ✅, puntos clave y llamada a la acción, máximo 500 caracteres",
  "etiquetas": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "categoria": "una de: Electrónica e informática / Teléfonos móviles / Electrodomésticos / Videojuegos / Varios"
}}"""

    try:
        raw = ai_service._llamar_ia(prompt, max_tokens=600).strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())
    except Exception as e:
        logger.error(f"IA marketplace error: {e}")
        raise HTTPException(status_code=500, detail=f"Error IA: {str(e)}")
