"""
Servicio de auditoría — registra acciones sensibles en la tabla audit_logs.
Las entradas son append-only (nunca se modifican ni eliminan por código de negocio).
"""
import logging
from typing import Optional
from fastapi import Request
from sqlalchemy.orm import Session

from app.models.sistema.audit_log import AuditLog

_log = logging.getLogger("audit")


def _get_ip(request: Optional[Request]) -> Optional[str]:
    if request is None:
        return None
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def registrar(
    db: Session,
    accion: str,
    negocio_id: Optional[int] = None,
    recurso: Optional[str] = None,
    detalle: Optional[str] = None,
    request: Optional[Request] = None,
) -> None:
    """
    Registra una entrada de auditoría. No lanza excepción — un fallo de auditoría
    no debe interrumpir la operación principal.
    """
    try:
        entry = AuditLog(
            negocio_id=negocio_id,
            accion=accion,
            recurso=recurso,
            detalle=detalle,
            ip=_get_ip(request),
        )
        db.add(entry)
        db.flush()  # persiste en la misma transacción del caller
        _log.info("AUDIT negocio=%s accion=%s recurso=%s ip=%s", negocio_id, accion, recurso, entry.ip)
    except Exception as exc:
        _log.error("Error registrando audit log (accion=%s): %s", accion, exc)
