from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.dependencies import get_current_user
from app.models.catalogo.categoria import Categoria
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.catalogo.categoria import CategoriaCrear, CategoriaRespuesta

router = APIRouter(prefix="/api/v1/categorias", tags=["Categorias"])


@router.get("/", response_model=List[CategoriaRespuesta])
def listar_categorias(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Categoria)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Categoria.negocio_id == current_user.id)
    return q.order_by(Categoria.nombre).all()


@router.post("/", response_model=CategoriaRespuesta, status_code=201)
def crear_categoria(
    datos: CategoriaCrear,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    negocio_id = current_user.id if current_user.rol != RolUsuario.superadmin else None
    categoria = Categoria(
        nombre=datos.nombre,
        emoji=datos.emoji,
        negocio_id=negocio_id,
    )
    db.add(categoria)
    db.commit()
    db.refresh(categoria)
    return categoria


@router.delete("/{categoria_id}", status_code=204)
def eliminar_categoria(
    categoria_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Categoria).filter(Categoria.id == categoria_id)
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Categoria.negocio_id == current_user.id)
    categoria = q.first()
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    db.delete(categoria)
    db.commit()
