from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.dependencies import get_current_user
from app.models.negocio.perfil_negocio import PerfilNegocio
from app.models.auth.usuario import Usuario
from app.schemas.negocio.perfil_negocio import PerfilNegocioCrear, PerfilNegocioActualizar, PerfilNegocioRespuesta

router = APIRouter(prefix="/api/v1/perfil", tags=["Perfil"])


def _get_perfil(db: Session, negocio_id: int) -> PerfilNegocio | None:
    return db.query(PerfilNegocio).filter(PerfilNegocio.negocio_id == negocio_id).first()


@router.get("/", response_model=Optional[PerfilNegocioRespuesta])
def obtener_perfil(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return _get_perfil(db, current_user.id)


@router.post("/", response_model=PerfilNegocioRespuesta, status_code=201)
def crear_perfil(
    datos: PerfilNegocioCrear,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if _get_perfil(db, current_user.id):
        raise HTTPException(status_code=409, detail="El perfil ya existe. Usa PUT para actualizarlo.")
    perfil = PerfilNegocio(negocio_id=current_user.id, **datos.model_dump(exclude_none=True))
    db.add(perfil)
    db.commit()
    db.refresh(perfil)
    return perfil


@router.put("/", response_model=PerfilNegocioRespuesta)
def actualizar_perfil(
    datos: PerfilNegocioActualizar,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    perfil = _get_perfil(db, current_user.id)
    if not perfil:
        perfil = PerfilNegocio(negocio_id=current_user.id)
        db.add(perfil)
    for campo, valor in datos.model_dump(exclude_none=True).items():
        setattr(perfil, campo, valor)
    db.commit()
    db.refresh(perfil)
    return perfil
