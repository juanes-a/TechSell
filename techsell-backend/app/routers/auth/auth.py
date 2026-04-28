import logging
import time
from collections import defaultdict
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_superadmin
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.auth.usuario import UsuarioCrear, UsuarioLogin, UsuarioRespuesta, Token
from app.services.auth.auth_service import (
    hash_password, verify_password,
    create_access_token, create_refresh_token, decode_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Auth"])
_log = logging.getLogger("auth")

# ── Rate limiting en memoria ────────────────────────────────────────────────
# { ip: [timestamp_intento, ...] }
_intentos: dict[str, list[float]] = defaultdict(list)
_intentos_lock = Lock()

_MAX_INTENTOS = 5       # fallos permitidos
_VENTANA_SEG  = 15 * 60 # ventana de 15 minutos


def _check_rate_limit(ip: str) -> None:
    """Lanza 429 si la IP superó el límite de intentos fallidos."""
    ahora = time.monotonic()
    with _intentos_lock:
        # Descartar intentos fuera de la ventana
        _intentos[ip] = [t for t in _intentos[ip] if ahora - t < _VENTANA_SEG]
        if len(_intentos[ip]) >= _MAX_INTENTOS:
            restante = int(_VENTANA_SEG - (ahora - _intentos[ip][0]))
            _log.warning("Rate limit alcanzado para IP %s", ip)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Demasiados intentos fallidos. Espera {restante // 60} min {restante % 60} s.",
                headers={"Retry-After": str(restante)},
            )


def _registrar_fallo(ip: str) -> None:
    ahora = time.monotonic()
    with _intentos_lock:
        _intentos[ip].append(ahora)


def _limpiar_fallos(ip: str) -> None:
    with _intentos_lock:
        _intentos.pop(ip, None)


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=UsuarioRespuesta, status_code=status.HTTP_201_CREATED)
def registrar_negocio(
    datos: UsuarioCrear,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_superadmin),
):
    if db.query(Usuario).filter(Usuario.email == datos.email).first():
        raise HTTPException(status_code=400, detail="El email ya está registrado")

    usuario = Usuario(
        nombre=datos.nombre,
        email=datos.email,
        password_hash=hash_password(datos.password),
        rol=datos.rol,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


@router.post("/login", response_model=Token)
def login(datos: UsuarioLogin, request: Request, db: Session = Depends(get_db)):
    ip = _get_client_ip(request)
    _check_rate_limit(ip)

    usuario = db.query(Usuario).filter(Usuario.email == datos.email).first()
    if not usuario or not verify_password(datos.password, usuario.password_hash):
        _registrar_fallo(ip)
        _log.warning("Login fallido para email=%s desde IP=%s", datos.email, ip)
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")
    if not usuario.activo:
        _registrar_fallo(ip)
        raise HTTPException(status_code=403, detail="Cuenta desactivada")

    _limpiar_fallos(ip)
    claims = {"sub": str(usuario.id), "rol": usuario.rol.value}
    return Token(
        access_token=create_access_token(claims),
        refresh_token=create_refresh_token(claims),
        usuario=usuario,
    )


class RefreshRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    """Emite un nuevo access_token a partir de un refresh_token válido."""
    from jose import JWTError
    try:
        payload = decode_refresh_token(body.refresh_token)
        usuario_id = payload.get("sub")
        if not usuario_id:
            raise JWTError("sub ausente")
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado",
        )

    usuario = db.query(Usuario).filter(Usuario.id == int(usuario_id)).first()
    if not usuario or not usuario.activo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario inactivo")

    new_token = create_access_token({"sub": str(usuario.id), "rol": usuario.rol.value})
    return AccessTokenResponse(access_token=new_token)


@router.get("/me", response_model=UsuarioRespuesta)
def me(current_user: Usuario = Depends(get_current_user)):
    return current_user


# ── Endpoints exclusivos de superadmin ──────────────────────────────────────

@router.get("/negocios", response_model=list[UsuarioRespuesta])
def listar_negocios(
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_superadmin),
):
    return db.query(Usuario).filter(Usuario.rol == RolUsuario.negocio).all()


@router.patch("/negocios/{usuario_id}/desactivar", response_model=UsuarioRespuesta)
def desactivar_negocio(
    usuario_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_superadmin),
):
    usuario = db.query(Usuario).filter(
        Usuario.id == usuario_id,
        Usuario.rol == RolUsuario.negocio,
    ).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Negocio no encontrado")
    usuario.activo = False
    db.commit()
    db.refresh(usuario)
    return usuario
