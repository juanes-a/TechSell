import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.auth.usuario import Usuario

logger = logging.getLogger("canales")

router = APIRouter(prefix="/api/v1/canales", tags=["Canales"])


# ── Helpers Evolution API ──────────────────────────────────────────────

def _evo_headers() -> dict:
    return {"apikey": settings.evolution_api_key, "Content-Type": "application/json"}


def _evo_get(path: str, timeout: int = 10) -> dict:
    resp = httpx.get(
        f"{settings.evolution_api_url}{path}",
        headers=_evo_headers(),
        timeout=timeout,
    )
    return resp.json() if resp.is_success else {}


def _evo_post(path: str, body: dict, timeout: int = 15) -> dict:
    resp = httpx.post(
        f"{settings.evolution_api_url}{path}",
        json=body,
        headers=_evo_headers(),
        timeout=timeout,
    )
    return resp.json()


def _evo_delete(path: str, timeout: int = 10) -> None:
    try:
        httpx.delete(
            f"{settings.evolution_api_url}{path}",
            headers=_evo_headers(),
            timeout=timeout,
        )
    except Exception as exc:
        logger.warning("Error en DELETE Evolution API %s: %s", path, exc)


# ── Schemas ────────────────────────────────────────────────────────────

class WaStatusResponse(BaseModel):
    connected: bool
    qr: str | None = None
    number: str | None = None
    instance_name: str | None = None


# ══════════════════════════════════════════════════════════════════════
# GET /api/v1/canales/whatsapp/status
# ══════════════════════════════════════════════════════════════════════

@router.get("/whatsapp/status", response_model=WaStatusResponse)
def whatsapp_status(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Consulta el estado de la instancia WhatsApp del negocio en Evolution API."""
    instance_name = current_user.whatsapp_instance
    if not instance_name:
        return WaStatusResponse(connected=False)

    try:
        data = _evo_get(f"/instance/connectionState/{instance_name}")
        state = data.get("instance", {}).get("state", "close")
        connected = state == "open"

        # Sincronizar estado en BD si cambió
        if connected != current_user.whatsapp_connected:
            current_user.whatsapp_connected = connected
            db.commit()

        qr = None
        if not connected:
            # Pedir QR fresco
            qr_data = _evo_get(f"/instance/connect/{instance_name}")
            qr = qr_data.get("base64") or qr_data.get("qrcode", {}).get("base64")

        return WaStatusResponse(
            connected=connected,
            qr=qr,
            number=current_user.whatsapp_number,
            instance_name=instance_name,
        )

    except Exception as exc:
        logger.error("Error consultando estado WhatsApp para %s: %s", instance_name, exc)
        return WaStatusResponse(
            connected=False,
            instance_name=instance_name,
        )


# ══════════════════════════════════════════════════════════════════════
# POST /api/v1/canales/whatsapp/connect
# ══════════════════════════════════════════════════════════════════════

@router.post("/whatsapp/connect", response_model=WaStatusResponse)
def whatsapp_connect(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Crea una instancia en Evolution API y devuelve el QR para escanear."""
    instance_name = f"negocio_{current_user.id}"

    try:
        resp_data = _evo_post(
            "/instance/create",
            {
                "instanceName": instance_name,
                "qrcode": True,
                "integration": "WHATSAPP-BAILEYS",
            },
        )
        logger.info("Evolution API create instance → %s", resp_data)
    except Exception as exc:
        logger.error("Error creando instancia WhatsApp: %s", exc)
        raise HTTPException(status_code=502, detail="No se pudo contactar Evolution API")

    # Extraer QR del response (distintos campos según versión de Evolution API)
    qr = (
        resp_data.get("qrcode", {}).get("base64")
        or resp_data.get("base64")
        or None
    )

    # Si la instancia ya existía, pedir el QR actual
    if not qr:
        try:
            qr_data = _evo_get(f"/instance/connect/{instance_name}")
            qr = qr_data.get("base64") or qr_data.get("qrcode", {}).get("base64")
        except Exception:
            pass

    # Persistir nombre de instancia en BD
    current_user.whatsapp_instance = instance_name
    current_user.whatsapp_connected = False
    db.commit()

    return WaStatusResponse(
        connected=False,
        qr=qr,
        instance_name=instance_name,
    )


# ══════════════════════════════════════════════════════════════════════
# DELETE /api/v1/canales/whatsapp/disconnect
# ══════════════════════════════════════════════════════════════════════

@router.delete("/whatsapp/disconnect")
def whatsapp_disconnect(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Elimina la instancia de Evolution API y limpia el estado en BD."""
    instance_name = current_user.whatsapp_instance

    if instance_name:
        _evo_delete(f"/instance/delete/{instance_name}")

    current_user.whatsapp_instance  = None
    current_user.whatsapp_number    = None
    current_user.whatsapp_connected = False
    db.commit()

    return {"disconnected": True}
