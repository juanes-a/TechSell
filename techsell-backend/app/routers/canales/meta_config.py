import logging
from datetime import datetime, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.canales.meta_config import MetaConfig
from app.models.auth.usuario import Usuario
from app.services.sistema.audit_service import registrar as audit
from app.services.auth.auth_service import verify_password

logger = logging.getLogger("meta_config")

router = APIRouter(prefix="/api/v1/canales/meta", tags=["Meta Config"])

_MASKED = "***configurado***"
_GRAPH  = "https://graph.facebook.com/v19.0"


# ── Schemas ─────────────────────────────────────────────────────────

class MetaConfigIn(BaseModel):
    page_access_token: Optional[str] = None
    page_id:           Optional[str] = None
    app_secret:        Optional[str] = None
    ig_access_token:   Optional[str] = None
    ig_user_id:        Optional[str] = None


class MetaConfigOut(BaseModel):
    page_access_token: str = ""
    page_id:           str = ""
    app_secret:        str = ""
    ig_access_token:   str = ""
    ig_user_id:        str = ""
    facebook_activo:   bool = False
    instagram_activo:  bool = False


class RealMetaConfigOut(BaseModel):
    page_access_token: str = ""
    app_secret:        str = ""
    ig_access_token:   str = ""
    ig_user_id:        str = ""
    page_id:           str = ""
    facebook_activo:   bool = False
    instagram_activo:  bool = False


# ── Helpers ──────────────────────────────────────────────────────────

def _mask(value: str | None) -> str:
    return _MASKED if value else ""


def _to_out(cfg: MetaConfig) -> MetaConfigOut:
    return MetaConfigOut(
        page_access_token=_mask(cfg.page_access_token),
        page_id=cfg.page_id or "",
        app_secret=_mask(cfg.app_secret),
        ig_access_token=_mask(cfg.ig_access_token),
        ig_user_id=cfg.ig_user_id or "",
        facebook_activo=cfg.facebook_activo,
        instagram_activo=cfg.instagram_activo,
    )


def _apply_token(current: str | None, incoming: str | None) -> str | None:
    """
    Reglas para campos de token:
    - None (no enviado)      → no cambiar
    - "***configurado***"    → no cambiar
    - "" (vacío)             → limpiar (None)
    - cualquier otro valor   → guardar nuevo valor
    """
    if incoming is None or incoming == _MASKED:
        return current
    return incoming or None


# ── GET /api/v1/canales/meta ─────────────────────────────────────────

@router.get("/", response_model=MetaConfigOut)
def obtener_config(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    if not cfg:
        return MetaConfigOut()
    return _to_out(cfg)


# ── PUT /api/v1/canales/meta ─────────────────────────────────────────

@router.put("/", response_model=MetaConfigOut)
def guardar_config(
    data: MetaConfigIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    if not cfg:
        cfg = MetaConfig(negocio_id=current_user.id)
        db.add(cfg)

    # Tokens — protegidos con sentinel
    cfg.page_access_token = _apply_token(cfg.page_access_token, data.page_access_token)
    cfg.app_secret        = _apply_token(cfg.app_secret,        data.app_secret)
    cfg.ig_access_token   = _apply_token(cfg.ig_access_token,   data.ig_access_token)

    # Campos no sensibles — actualizar si se enviaron
    if data.page_id is not None:
        cfg.page_id = data.page_id or None
    if data.ig_user_id is not None:
        cfg.ig_user_id = data.ig_user_id or None

    # Recomputar estado activo
    cfg.facebook_activo  = bool(cfg.page_access_token and cfg.page_id)
    cfg.instagram_activo = bool(cfg.ig_access_token and cfg.ig_user_id)

    audit(db, "meta_config.update", negocio_id=current_user.id, recurso=f"negocio:{current_user.id}", request=request)
    db.commit()
    db.refresh(cfg)
    return _to_out(cfg)


# ── DELETE /api/v1/canales/meta/facebook ─────────────────────────────

@router.delete("/facebook")
def desconectar_facebook(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    if cfg:
        cfg.page_access_token = None
        cfg.page_id           = None
        cfg.app_secret        = None
        cfg.facebook_activo   = False
        audit(db, "meta_config.facebook.disconnect", negocio_id=current_user.id, request=request)
        db.commit()
    return {"desconectado": True}


# ── DELETE /api/v1/canales/meta/instagram ────────────────────────────

@router.delete("/instagram")
def desconectar_instagram(
    request: Request,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    if cfg:
        cfg.ig_access_token  = None
        cfg.ig_user_id       = None
        cfg.instagram_activo = False
        audit(db, "meta_config.instagram.disconnect", negocio_id=current_user.id, request=request)
        db.commit()
    return {"desconectado": True}


# ── POST /api/v1/canales/meta/revelar ─────────────────────────────────
# Requiere re-autenticación: el usuario debe confirmar su contraseña actual.

class RevelarRequest(BaseModel):
    password: str


@router.post("/revelar", response_model=RealMetaConfigOut)
def revelar_tokens(
    body: RevelarRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    # Re-autenticación obligatoria
    if not verify_password(body.password, current_user.password_hash):
        logger.warning(
            "Intento fallido de revelar tokens — negocio_id=%d ip=%s ts=%s",
            current_user.id,
            request.client.host if request.client else "unknown",
            datetime.now(timezone.utc).isoformat(),
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Contraseña incorrecta",
        )

    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    if not cfg:
        return RealMetaConfigOut()

    logger.warning(
        "TOKENS REVELADOS — negocio_id=%d ip=%s ts=%s",
        current_user.id,
        request.client.host if request.client else "unknown",
        datetime.now(timezone.utc).isoformat(),
    )
    audit(db, "meta_config.tokens.revealed", negocio_id=current_user.id,
          detalle="Tokens Meta revelados tras re-autenticación", request=request)
    db.commit()

    return RealMetaConfigOut(
        page_access_token=cfg.page_access_token or "",
        app_secret=cfg.app_secret or "",
        ig_access_token=cfg.ig_access_token or "",
        ig_user_id=cfg.ig_user_id or "",
        page_id=cfg.page_id or "",
        facebook_activo=cfg.facebook_activo,
        instagram_activo=cfg.instagram_activo,
    )


# ── POST /api/v1/canales/meta/test/facebook ──────────────────────────

@router.post("/test/facebook")
def test_facebook(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    token = cfg.page_access_token if cfg else None
    if not token:
        return {"ok": False, "nombre_pagina": ""}

    try:
        resp = httpx.get(f"{_GRAPH}/me", params={"access_token": token}, timeout=10)
        data = resp.json()
        if resp.is_success and "name" in data:
            return {"ok": True, "nombre_pagina": data["name"]}
        error = data.get("error", {}).get("message", "Token inválido")
        logger.warning("Test Facebook falló: %s", error)
        return {"ok": False, "nombre_pagina": ""}
    except Exception as exc:
        logger.error("Error probando token Facebook: %s", exc)
        return {"ok": False, "nombre_pagina": ""}


# ── POST /api/v1/canales/meta/test/instagram ─────────────────────────

@router.post("/test/instagram")
def test_instagram(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == current_user.id).first()
    token      = cfg.ig_access_token if cfg else None
    ig_user_id = cfg.ig_user_id      if cfg else None
    if not token or not ig_user_id:
        return {"ok": False, "username": ""}

    try:
        resp = httpx.get(
            f"{_GRAPH}/{ig_user_id}",
            params={"fields": "username", "access_token": token},
            timeout=10,
        )
        data = resp.json()
        if resp.is_success and "username" in data:
            return {"ok": True, "username": data["username"]}
        error = data.get("error", {}).get("message", "Token inválido")
        logger.warning("Test Instagram falló: %s", error)
        return {"ok": False, "username": ""}
    except Exception as exc:
        logger.error("Error probando token Instagram: %s", exc)
        return {"ok": False, "username": ""}
