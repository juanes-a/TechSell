from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.dependencies import get_current_user
from app.models.catalogo.foto_producto import FotoProducto
from app.models.catalogo.producto import Producto
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.catalogo.foto_producto import FotoProductoRespuesta
from app.services.media.cloudinary_service import subir_foto, eliminar_foto

router = APIRouter(prefix="/api/v1/productos", tags=["Fotos"])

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


def _verificar_producto(db: Session, producto_id: int, usuario: Usuario) -> Producto:
    q = db.query(Producto).filter(Producto.id == producto_id)
    if usuario.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == usuario.id)
    producto = q.first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.post("/{producto_id}/fotos", response_model=FotoProductoRespuesta)
async def subir_foto_producto(
    producto_id: int,
    es_principal: bool = False,
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    _verificar_producto(db, producto_id, current_user)

    contenido = await archivo.read()
    _validar_imagen(archivo, contenido)
    # Nombre generado internamente — nunca se usa archivo.filename para evitar path traversal
    import uuid
    nombre_seguro = f"prod_{producto_id}_{uuid.uuid4().hex[:12]}"
    url = subir_foto(contenido, nombre_seguro, negocio_id=current_user.id, producto_id=producto_id)

    total_fotos = db.query(FotoProducto).filter(FotoProducto.producto_id == producto_id).count()

    # Auto-set es_principal=True if this is the first photo
    if total_fotos == 0:
        es_principal = True

    if es_principal:
        db.query(FotoProducto).filter(
            FotoProducto.producto_id == producto_id,
            FotoProducto.es_principal == True,
        ).update({"es_principal": False})

    foto = FotoProducto(
        producto_id=producto_id,
        url_cloudinary=url,
        es_principal=es_principal,
        orden=total_fotos,
    )
    db.add(foto)
    db.commit()
    db.refresh(foto)
    return foto


@router.get("/{producto_id}/fotos", response_model=List[FotoProductoRespuesta])
def listar_fotos(
    producto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    _verificar_producto(db, producto_id, current_user)
    return db.query(FotoProducto).filter(
        FotoProducto.producto_id == producto_id
    ).order_by(FotoProducto.orden).all()


@router.delete("/{producto_id}/fotos/{foto_id}")
def eliminar_foto_producto(
    producto_id: int,
    foto_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    _verificar_producto(db, producto_id, current_user)
    foto = db.query(FotoProducto).filter(
        FotoProducto.id == foto_id,
        FotoProducto.producto_id == producto_id,
    ).first()
    if not foto:
        raise HTTPException(status_code=404, detail="Foto no encontrada")
    eliminar_foto(foto.url_cloudinary)
    db.delete(foto)
    db.commit()
    return {"mensaje": "Foto eliminada correctamente"}
