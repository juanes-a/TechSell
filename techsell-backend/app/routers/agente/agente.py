"""
API router for the cookie-based messaging agent.

Endpoints:
  GET  /config              → current agent config
  PUT  /config              → save config (platforms, interval)
  POST /ig/cookies          → save encrypted IG cookies
  DELETE /ig/cookies        → remove IG cookies
  POST /sincronizar         → trigger a manual sync (async job)
  GET  /estado/{job_id}     → poll sync job status
  GET  /logs                → last 20 sync log entries
"""
import base64
import json
import logging
import os
import tempfile
import threading
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.dependencies import get_current_user
from app.models.agente.agente import AgenteConfig, AgenteSyncLog
from app.models.auth.usuario import Usuario
from app.services.auth.encryption_service import encrypt, decrypt

logger = logging.getLogger("agente_router")
router = APIRouter(prefix="/api/v1/agente", tags=["Agente de Mensajes"])

_jobs: dict = {}              # job_id → { estado, mensaje, ... private _event/_input_valor }
_syncs_activos: set = set()   # negocio_ids con un sync programado en curso

# Persistent FB sessions: negocio_id → {thread, stop_event, estado}
_persistent_sessions: dict = {}


# ── Schemas ───────────────────────────────────────────────────────────────────

class ConfigRequest(BaseModel):
    fb_activo:          bool = False
    ig_activo:          bool = False
    activo:             bool = False
    intervalo_minutos:  int  = 30


class IgCookiesRequest(BaseModel):
    cookies_json: str
    perfil_nombre: str = ""


class FbPinRequest(BaseModel):
    pin: str


class InputRequest(BaseModel):
    valor: str


# ── Config endpoints ──────────────────────────────────────────────────────────

@router.get("/config")
def obtener_config(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if not config:
        return {
            "fb_activo": False,
            "ig_activo": False,
            "ig_perfil_nombre": None,
            "ig_conectado": False,
            "activo": False,
            "intervalo_minutos": 30,
        }
    return {
        "fb_activo":          config.fb_activo,
        "fb_pin_guardado":    bool(config.fb_pin_cifrado),
        "ig_activo":          config.ig_activo,
        "ig_perfil_nombre":   config.ig_perfil_nombre,
        "ig_conectado":       bool(config.ig_cookies_cifradas),
        "activo":             config.activo,
        "intervalo_minutos":  config.intervalo_minutos,
        "actualizado_en":     config.actualizado_en,
    }


@router.put("/config")
def guardar_config(
    datos: ConfigRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if datos.intervalo_minutos < 1:
        raise HTTPException(status_code=400, detail="El intervalo mínimo es de 1 minuto")

    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()

    if config:
        config.fb_activo          = datos.fb_activo
        config.ig_activo          = datos.ig_activo
        config.activo             = datos.activo
        config.intervalo_minutos  = datos.intervalo_minutos
    else:
        config = AgenteConfig(
            negocio_id=current_user.id,
            fb_activo=datos.fb_activo,
            ig_activo=datos.ig_activo,
            activo=datos.activo,
            intervalo_minutos=datos.intervalo_minutos,
        )
        db.add(config)

    db.commit()

    # Sync APScheduler job
    _sync_scheduler(current_user.id, config)

    return {"ok": True}


# ── Facebook PIN (E2E encryption) ────────────────────────────────────────────

@router.post("/fb/pin")
def guardar_fb_pin(
    datos: FbPinRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """Save the Facebook E2E encryption PIN so the bot can enter it automatically."""
    if not datos.pin.strip().isdigit():
        raise HTTPException(status_code=400, detail="El PIN debe ser numérico")

    cifrado = encrypt(datos.pin.strip())
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if config:
        config.fb_pin_cifrado = cifrado
    else:
        config = AgenteConfig(
            negocio_id=current_user.id,
            fb_pin_cifrado=cifrado,
        )
        db.add(config)
    db.commit()
    return {"ok": True, "mensaje": "PIN guardado correctamente"}


@router.delete("/fb/pin")
def eliminar_fb_pin(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if config:
        config.fb_pin_cifrado = None
        db.commit()
    return {"ok": True}


# ── Instagram cookies ─────────────────────────────────────────────────────────

@router.post("/ig/cookies")
def guardar_ig_cookies(
    datos: IgCookiesRequest,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    try:
        parsed = json.loads(datos.cookies_json)
        if not isinstance(parsed, list):
            raise ValueError("Debe ser un array JSON")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JSON inválido: {e}")

    cifradas = encrypt(datos.cookies_json)

    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if config:
        config.ig_cookies_cifradas = cifradas
        config.ig_perfil_nombre    = datos.perfil_nombre or config.ig_perfil_nombre
    else:
        config = AgenteConfig(
            negocio_id=current_user.id,
            ig_cookies_cifradas=cifradas,
            ig_perfil_nombre=datos.perfil_nombre,
        )
        db.add(config)

    db.commit()
    return {"ok": True, "mensaje": "Cookies de Instagram guardadas correctamente"}


@router.delete("/ig/cookies")
def eliminar_ig_cookies(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if config:
        config.ig_cookies_cifradas = None
        config.ig_activo = False
        db.commit()
    return {"ok": True}


# ── Manual sync ───────────────────────────────────────────────────────────────

@router.post("/sincronizar")
def sincronizar(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    plataforma: Optional[str] = None,
):
    """
    Trigger a manual sync.
    - plataforma=None  → both FB and IG (respects config flags)
    - plataforma='fb'  → only Facebook (bypasses ig_activo check)
    - plataforma='ig'  → only Instagram (bypasses fb_activo check)
    """
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == current_user.id
    ).first()
    if not config:
        raise HTTPException(status_code=400, detail="Configura el agente antes de sincronizar")

    from app.models.marketplace.marketplace import MarketplaceCuenta
    fb_cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == current_user.id
    ).first()
    fb_disponible = bool(fb_cuenta and fb_cuenta.cookies_cifradas)

    if plataforma == "fb" and not fb_disponible:
        raise HTTPException(status_code=400, detail="No hay cookies de Facebook configuradas")
    elif plataforma == "ig" and not config.ig_cookies_cifradas:
        raise HTTPException(status_code=400, detail="No hay cookies de Instagram configuradas")
    elif not plataforma and not config.fb_activo and not config.ig_activo:
        raise HTTPException(status_code=400, detail="Activa al menos una plataforma")

    job_id = str(uuid.uuid4())
    _jobs[job_id] = {
        "estado": "ejecutando",
        "mensaje": "Escaneando conversaciones...",
        "plataforma": plataforma or "ambas",
    }

    threading.Thread(
        target=_run_sync,
        args=(job_id, current_user.id, plataforma),
        daemon=True,
    ).start()

    return {"job_id": job_id, "plataforma": plataforma or "ambas"}


@router.get("/estado/{job_id}")
def estado_job(
    job_id: str,
    current_user: Usuario = Depends(get_current_user),
):
    if job_id not in _jobs:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    # Strip private threading internals before returning
    return {k: v for k, v in _jobs[job_id].items() if not k.startswith("_")}


@router.post("/input/{job_id}")
def responder_input(
    job_id: str,
    datos: InputRequest,
    current_user: Usuario = Depends(get_current_user),
):
    """Provide input (e.g. PIN) to a paused sync job."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    if job.get("estado") != "esperando_input":
        raise HTTPException(status_code=400, detail="El job no está esperando input")
    job["_input_valor"] = datos.valor.strip()
    event: threading.Event = job.get("_event")
    if event:
        event.set()
    return {"ok": True}


# ── Logs ──────────────────────────────────────────────────────────────────────

@router.get("/logs")
def obtener_logs(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
    limite: int = 100,
):
    logs = (
        db.query(AgenteSyncLog)
        .filter(AgenteSyncLog.negocio_id == current_user.id)
        .order_by(AgenteSyncLog.id.desc())
        .limit(min(limite, 500))
        .all()
    )
    return [
        {
            "id":                  l.id,
            "plataforma":          l.plataforma,
            "estado":              l.estado,
            "mensajes_procesados": l.mensajes_procesados,
            "respuestas_enviadas": l.respuestas_enviadas,
            "error_mensaje":       l.error_mensaje,
            "iniciado_en":         l.iniciado_en.isoformat() if l.iniciado_en else None,
            "finalizado_en":       l.finalizado_en.isoformat() if l.finalizado_en else None,
        }
        for l in logs
    ]


@router.get("/persistente/estado")
def estado_persistente(
    current_user: Usuario = Depends(get_current_user),
):
    """Estado del agente persistente de Facebook para el negocio actual."""
    session = _persistent_sessions.get(current_user.id)
    if not session:
        return {"activo": False, "estado": "no_iniciado"}
    return {
        "activo": session["thread"].is_alive(),
        "estado": session["estado"],
    }


# ── Background job runner ─────────────────────────────────────────────────────

def _make_solicitar_input(job_id: str, negocio_id: int):
    """
    Returns a callback the bot can call when it needs human input.
    Pauses the job, serves a screenshot to the panel, and blocks until
    the user submits a response via POST /agente/input/{job_id}.

    When the input type is 'pin_facebook', the PIN is automatically saved
    encrypted to AgenteConfig so future syncs enter it without interruption.
    """
    def solicitar_input(tipo: str, descripcion: str, screenshot_path: str = None) -> str | None:
        screenshot_b64 = None
        if screenshot_path:
            try:
                with open(screenshot_path, "rb") as f:
                    screenshot_b64 = base64.b64encode(f.read()).decode()
            except Exception:
                pass

        event = threading.Event()
        _jobs[job_id].update({
            "estado":        "esperando_input",
            "mensaje":       descripcion,
            "tipo_input":    tipo,
            "screenshot_b64": screenshot_b64,
            "_event":        event,
            "_input_valor":  None,
        })
        logger.info("Job %s pausado esperando input tipo=%s", job_id, tipo)

        # Block up to 10 minutes for user response
        event.wait(timeout=600)

        valor = _jobs[job_id].get("_input_valor")
        _jobs[job_id].update({
            "estado":        "ejecutando",
            "mensaje":       "Retomando sincronización...",
            "tipo_input":    None,
            "screenshot_b64": None,
            "_event":        None,
        })

        # Auto-save Facebook PIN so future syncs don't need to ask again
        if tipo == "pin_facebook" and valor and valor.strip().isdigit():
            try:
                from app.database import SessionLocal
                from app.services.auth.encryption_service import encrypt
                _db = SessionLocal()
                try:
                    cfg = _db.query(AgenteConfig).filter(
                        AgenteConfig.negocio_id == negocio_id
                    ).first()
                    if cfg:
                        cfg.fb_pin_cifrado = encrypt(valor.strip())
                        _db.commit()
                        logger.info(
                            "PIN de Facebook guardado automáticamente para negocio %d",
                            negocio_id,
                        )
                finally:
                    _db.close()
            except Exception as e:
                logger.warning("No se pudo guardar el PIN automáticamente: %s", e)

        return valor

    return solicitar_input


def _run_sync(job_id: str, negocio_id: int, solo_plataforma: str = None):
    from app.database import SessionLocal
    from app.services.agente.agente_service import ejecutar_sincronizacion

    db = SessionLocal()
    solicitar_input = _make_solicitar_input(job_id, negocio_id)
    try:
        resultado = ejecutar_sincronizacion(
            negocio_id, db,
            solicitar_input=solicitar_input,
            solo_plataforma=solo_plataforma,
        )
        fb  = resultado.get("fb", 0)
        ig  = resultado.get("ig", 0)
        err = resultado.get("errores", [])
        total = fb + ig

        if err and total == 0:
            _jobs[job_id] = {
                "estado": "error",
                "mensaje": "; ".join(err),
                "plataforma": _jobs[job_id].get("plataforma", "ambas"),
            }
        else:
            partes = []
            if fb:
                partes.append(f"{fb} resp. en Facebook")
            if ig:
                partes.append(f"{ig} resp. en Instagram")
            msg = ", ".join(partes) if partes else "Sin respuestas nuevas"
            if err:
                msg += f" (advertencias: {'; '.join(err)})"
            _jobs[job_id] = {
                "estado": "completado",
                "mensaje": msg,
                "total": total,
                "plataforma": _jobs[job_id].get("plataforma", "ambas"),
            }

    except Exception as e:
        logger.error("Sync job %s falló: %s", job_id, e)
        _jobs[job_id] = {
            "estado": "error",
            "mensaje": str(e),
            "plataforma": _jobs[job_id].get("plataforma", "ambas"),
        }
    finally:
        db.close()


# ── Persistent FB session helpers ─────────────────────────────────────────────

def _start_persistent_fb(negocio_id: int):
    """Start a persistent FB agent thread. No-op if already running."""
    session = _persistent_sessions.get(negocio_id)
    if session and session["thread"].is_alive():
        logger.info("Persistent FB ya activo para negocio %d", negocio_id)
        return

    stop_event = threading.Event()

    def _run():
        from app.database import SessionLocal
        from app.services.agente.agente_service import ejecutar_persistente_fb

        intentos = 0
        max_intentos = 10
        while intentos < max_intentos:
            if stop_event.is_set():
                break
            _persistent_sessions[negocio_id]["estado"] = "ejecutando"
            db = SessionLocal()
            try:
                ejecutar_persistente_fb(
                    negocio_id, db,
                    stop_event=stop_event,
                )
                # Normal exit (stop_event was set)
                break
            except Exception as e:
                intentos += 1
                espera = min(30 * intentos, 300)
                _persistent_sessions[negocio_id]["estado"] = f"error (intento {intentos})"
                logger.error(
                    "Persistent FB negocio %d crash intento %d/%d: %s. Reintentando en %ds",
                    negocio_id, intentos, max_intentos, e, espera,
                )
                for _ in range(espera):
                    if stop_event.is_set():
                        break
                    time.sleep(1)
            finally:
                db.close()

        _persistent_sessions[negocio_id]["estado"] = "detenido"
        logger.info("Persistent FB negocio %d terminado", negocio_id)

    thread = threading.Thread(target=_run, daemon=True, name=f"fb-agente-{negocio_id}")
    _persistent_sessions[negocio_id] = {
        "thread": thread,
        "stop_event": stop_event,
        "estado": "iniciando",
    }
    thread.start()
    logger.info("Persistent FB agent iniciado para negocio %d", negocio_id)


def _stop_persistent_fb(negocio_id: int):
    """Signal the persistent FB agent to stop and wait briefly for it."""
    session = _persistent_sessions.get(negocio_id)
    if not session:
        return
    session["stop_event"].set()
    logger.info("Stop signal enviado a persistent FB negocio %d", negocio_id)


# ── Scheduler integration ─────────────────────────────────────────────────────

def _sync_scheduler(negocio_id: int, config: AgenteConfig):
    """
    Manage background jobs for this negocio:
    - FB: persistent browser thread (starts/stops based on fb_activo + activo)
    - IG: APScheduler interval job
    """
    try:
        from app.services.automatizacion.scheduler import scheduler
        ig_job_id = f"agente_sync_ig_{negocio_id}"

        if config.activo:
            # Facebook — persistent mode
            if config.fb_activo:
                _start_persistent_fb(negocio_id)
            else:
                _stop_persistent_fb(negocio_id)

            # Instagram — interval-based
            if config.ig_activo:
                from apscheduler.triggers.interval import IntervalTrigger
                scheduler.add_job(
                    _scheduled_sync_ig,
                    trigger=IntervalTrigger(minutes=config.intervalo_minutos),
                    id=ig_job_id,
                    args=[negocio_id],
                    replace_existing=True,
                    misfire_grace_time=120,
                )
                logger.info(
                    "Agente IG programado para negocio %d cada %d min",
                    negocio_id, config.intervalo_minutos,
                )
            else:
                try:
                    scheduler.remove_job(ig_job_id)
                except Exception:
                    pass
        else:
            _stop_persistent_fb(negocio_id)
            try:
                scheduler.remove_job(ig_job_id)
                logger.info("Agente detenido para negocio %d", negocio_id)
            except Exception:
                pass

    except Exception as e:
        logger.warning("Error actualizando scheduler agente: %s", e)


def _scheduled_sync_ig(negocio_id: int):
    """Called by APScheduler for Instagram-only interval sync."""
    if negocio_id in _syncs_activos:
        logger.info("Sync IG negocio %d omitido — sync anterior en curso", negocio_id)
        return

    _syncs_activos.add(negocio_id)
    from app.database import SessionLocal
    from app.services.agente.agente_service import ejecutar_sincronizacion

    db = SessionLocal()
    try:
        result = ejecutar_sincronizacion(negocio_id, db, solo_plataforma="ig")
        logger.info("Sync IG programado negocio %d: %s", negocio_id, result)
    except Exception as e:
        logger.error("Sync IG programado negocio %d falló: %s", negocio_id, e)
    finally:
        _syncs_activos.discard(negocio_id)
        db.close()


def restaurar_jobs_agente():
    """Called on server startup to restore active agent sessions."""
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        configs = db.query(AgenteConfig).filter(AgenteConfig.activo == True).all()
        for config in configs:
            _sync_scheduler(config.negocio_id, config)
        if configs:
            logger.info("Restaurados %d agentes de mensajes", len(configs))
    except Exception as e:
        logger.error("Error restaurando jobs agente: %s", e)
    finally:
        db.close()
