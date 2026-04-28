"""
Orchestration service for the cookie-based messaging agent.

For each platform (Facebook / Instagram):
  1. Run the Playwright bot to scan for unread conversations.
  2. For each conversation, look up or create the Conversacion record in the DB.
  3. Save any new client messages as MensajeConversacion (tipo='cliente').
  4. Check whether we already replied last — if so, skip.
  5. Analyze purchase intent; escalate if needed.
  6. Generate AI response using the business profile + catalog.
  7. Send the response via Playwright.
  8. Save the response to the DB as MensajeConversacion (tipo='bot').
"""
import json
import logging
import os
import tempfile
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.agente.agente import AgenteConfig, AgenteSyncLog
from app.models.mensajes.conversacion import (
    Conversacion, MensajeConversacion,
    ModoHandoff, PlataformaConversacion,
)
from app.models.marketplace.marketplace import MarketplaceCuenta
from app.models.negocio.perfil_negocio import PerfilNegocio
from app.models.catalogo.producto import Producto, EstadoProducto
from app.services.ia.ai_service import ai_service
from app.services.auth.encryption_service import decrypt
from app.services.sistema.notificaciones import notificar_negocio

logger = logging.getLogger("agente_service")


# ── Context builders (reused from conversaciones router) ──────────────────────

def _build_perfil_dict(db: Session, negocio_id: int) -> dict:
    perfil = db.query(PerfilNegocio).filter(PerfilNegocio.negocio_id == negocio_id).first()
    if not perfil:
        return {}
    return {
        "nombre_negocio":       perfil.nombre or "",
        "descripcion":          perfil.descripcion or "",
        "ciudad":               perfil.ciudad or "",
        "barrio":               perfil.barrio or "",
        "modalidad":            perfil.modalidad.value if perfil.modalidad else "",
        "telefono":             perfil.telefono or "",
        "whatsapp":             perfil.whatsapp or "",
        "horario":              perfil.horario or "",
        "tono_bot":             perfil.tono_bot or "amigable",
        "mensaje_bienvenida":   perfil.mensaje_bienvenida or "",
        "preguntas_frecuentes": perfil.preguntas_frecuentes or "",
        "acepta_nequi":         perfil.acepta_nequi,
        "acepta_daviplata":     perfil.acepta_daviplata,
        "acepta_transferencia": perfil.acepta_transferencia,
        "acepta_efectivo":      perfil.acepta_efectivo,
        "acepta_credito":       perfil.acepta_credito,
        "otros_metodos_pago":   perfil.otros_metodos_pago or "",
        "hace_domicilios":      perfil.hace_domicilios,
        "costo_domicilio":      str(perfil.costo_domicilio) if perfil.costo_domicilio else "",
        "politica_garantia":    perfil.politica_garantia or "",
        "politica_devolucion":  perfil.politica_devolucion or "",
    }


def _build_catalogo(db: Session, negocio_id: int) -> list:
    productos = db.query(Producto).filter(
        Producto.negocio_id == negocio_id,
        Producto.estado == EstadoProducto.disponible,
    ).all()
    return [
        {
            "nombre":            p.nombre,
            "marca":             p.marca or "",
            "modelo":            p.modelo or "",
            "categoria":         p.categoria_obj.nombre if p.categoria_obj else "Sin categoría",
            "precio":            float(p.precio),
            "precio_negociable": p.precio_negociable,
            "precio_minimo":     float(p.precio_minimo) if p.precio_minimo else None,
            "descripcion":       p.descripcion_tecnica or "",
        }
        for p in productos
    ]


def _mensajes_to_historial(mensajes: list) -> list:
    """Convert bot message list [{texto, de_mi}] to AI service historial format."""
    historial = []
    for m in mensajes:
        role = "assistant" if m.get("de_mi") else "user"
        historial.append({"role": role, "content": m["texto"]})
    return historial


def _cargar_historial_db(db: Session, conv_id: int, limite: int = 40) -> list:
    """
    Loads the conversation history from the DB as the authoritative source.
    Much more reliable than scraped messages: includes full history, no
    viewport noise, consistent across sessions.
    Returns at most `limite` recent messages in AI historial format.
    """
    mensajes_db = (
        db.query(MensajeConversacion)
        .filter(
            MensajeConversacion.conversacion_id == conv_id,
            MensajeConversacion.tipo.in_(["cliente", "bot", "humano"]),
        )
        .order_by(MensajeConversacion.id.asc())
        .all()
    )
    # Keep only the tail to avoid token overflow
    if len(mensajes_db) > limite:
        mensajes_db = mensajes_db[-limite:]

    historial = []
    for m in mensajes_db:
        role = "user" if m.tipo == "cliente" else "assistant"
        historial.append({"role": role, "content": m.texto})
    return historial


# ── DB helpers ────────────────────────────────────────────────────────────────

def _get_or_create_conversacion(
    db: Session,
    negocio_id: int,
    sender_id: str,
    sender_name: str,
    plataforma: PlataformaConversacion,
) -> Conversacion:
    conv = db.query(Conversacion).filter(
        Conversacion.negocio_id == negocio_id,
        Conversacion.sender_id == sender_id,
        Conversacion.plataforma == plataforma,
        Conversacion.activa == True,
    ).first()
    if not conv:
        conv = Conversacion(
            negocio_id=negocio_id,
            sender_id=sender_id,
            nombre_cliente=sender_name,
            plataforma=plataforma,
        )
        db.add(conv)
        db.flush()
    elif sender_name and not conv.nombre_cliente:
        conv.nombre_cliente = sender_name
    return conv


def _ya_respondimos(conv: Conversacion, db: Session) -> bool:
    """True if the last message in this conversation was sent by the bot."""
    ultimo = (
        db.query(MensajeConversacion)
        .filter(MensajeConversacion.conversacion_id == conv.id)
        .order_by(MensajeConversacion.id.desc())
        .first()
    )
    if not ultimo:
        return False
    return ultimo.tipo in ("bot", "humano")


def _guardar_mensajes_cliente(db: Session, conv_id: int, mensajes: list) -> int:
    """
    Sync the scraped message list to the DB.

    Uses count-based deduplication instead of text-based: compares the number
    of client messages in the scrape vs the DB and saves only the tail (new ones).
    This handles repeated identical texts (e.g. client sending "Hola" twice).

    Returns the number of new messages actually saved.
    """
    mensajes_cliente = [m for m in mensajes if not m.get("de_mi")]
    if not mensajes_cliente:
        return 0

    db_count = db.query(MensajeConversacion).filter(
        MensajeConversacion.conversacion_id == conv_id,
        MensajeConversacion.tipo == "cliente",
    ).count()

    nuevos_n = max(0, len(mensajes_cliente) - db_count)

    # Cold-start guard: if the DB is empty (fresh conversation or reset), don't
    # flood the historial with the entire DOM viewport.  Save only the last 5
    # messages so the AI has recent context without old stale conversation noise.
    if db_count == 0 and nuevos_n > 5:
        nuevos_n = 5

    if nuevos_n == 0:
        # Scrape has same or fewer messages than DB (viewport scroll limit).
        # Fall back: check if the last scraped text differs from the last DB text.
        ultimo_db = (
            db.query(MensajeConversacion)
            .filter(
                MensajeConversacion.conversacion_id == conv_id,
                MensajeConversacion.tipo == "cliente",
            )
            .order_by(MensajeConversacion.id.desc())
            .first()
        )
        if ultimo_db and ultimo_db.texto != mensajes_cliente[-1]["texto"]:
            nuevos_n = 1
        else:
            return 0

    for m in mensajes_cliente[-nuevos_n:]:
        db.add(MensajeConversacion(
            conversacion_id=conv_id,
            tipo="cliente",
            texto=m["texto"],
        ))
    return nuevos_n


# ── Core orchestration ────────────────────────────────────────────────────────

def ejecutar_sincronizacion(
    negocio_id: int,
    db: Session,
    solicitar_input=None,
    solo_plataforma: str | None = None,
) -> dict:
    """
    Run a full sync for the given negocio.
      - solo_plataforma=None → both (respects fb_activo / ig_activo flags)
      - solo_plataforma='fb' → only Facebook (ignores ig_activo)
      - solo_plataforma='ig' → only Instagram (ignores fb_activo)
    Returns { fb: N, ig: N, errores: [...] }
    """
    config = db.query(AgenteConfig).filter(
        AgenteConfig.negocio_id == negocio_id
    ).first()
    if not config:
        raise ValueError("El Agente de Mensajes no está configurado")

    run_fb = solo_plataforma == "fb" or (solo_plataforma is None and config.fb_activo)
    run_ig = solo_plataforma == "ig" or (solo_plataforma is None and config.ig_activo)

    if not run_fb and not run_ig:
        return {"fb": 0, "ig": 0, "errores": ["Ninguna plataforma activa"]}

    perfil_dict = _build_perfil_dict(db, negocio_id)
    catalogo    = _build_catalogo(db, negocio_id)

    resultado = {"fb": 0, "ig": 0, "errores": []}

    # ── Facebook ──────────────────────────────────────────────────────────────
    if run_fb:
        fb_log = AgenteSyncLog(
            negocio_id=negocio_id,
            plataforma="facebook",
            estado="ejecutando",
        )
        db.add(fb_log)
        db.commit()
        try:
            resultado["fb"] = _sync_facebook(
                negocio_id, db, perfil_dict, catalogo,
                solicitar_input=solicitar_input,
            )
            fb_log.estado = "completado"
            fb_log.respuestas_enviadas = resultado["fb"]
        except Exception as e:
            logger.error("Error sync FB negocio %d: %s", negocio_id, e, exc_info=True)
            fb_log.estado = "error"
            fb_log.error_mensaje = repr(e)
            resultado["errores"].append(f"Facebook: {repr(e)}")
        finally:
            fb_log.finalizado_en = datetime.now(timezone.utc)
            db.commit()

    # ── Instagram ─────────────────────────────────────────────────────────────
    if run_ig:
        ig_log = AgenteSyncLog(
            negocio_id=negocio_id,
            plataforma="instagram",
            estado="ejecutando",
        )
        db.add(ig_log)
        db.commit()
        try:
            resultado["ig"] = _sync_instagram(
                negocio_id, db, config, perfil_dict, catalogo
            )
            ig_log.estado = "completado"
            ig_log.respuestas_enviadas = resultado["ig"]
        except Exception as e:
            logger.error("Error sync IG negocio %d: %s", negocio_id, e, exc_info=True)
            ig_log.estado = "error"
            ig_log.error_mensaje = repr(e)
            resultado["errores"].append(f"Instagram: {repr(e)}")
        finally:
            ig_log.finalizado_en = datetime.now(timezone.utc)
            db.commit()

    return resultado


# ── Platform-specific runners ─────────────────────────────────────────────────

def _sync_facebook(
    negocio_id: int,
    db: Session,
    perfil_dict: dict,
    catalogo: list,
    solicitar_input=None,
    persistente: bool = False,
    stop_event=None,
) -> int:
    from app.bots.facebook_agente_bot import FacebookAgenteBot, AgenteLoop

    cuenta = db.query(MarketplaceCuenta).filter(
        MarketplaceCuenta.negocio_id == negocio_id
    ).first()
    if not cuenta or not cuenta.cookies_cifradas:
        raise ValueError(
            "No hay cookies de Facebook. Configúralas en Configuración → Marketplace."
        )

    cookies = json.loads(decrypt(cuenta.cookies_cifradas))

    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    try:
        json.dump(cookies, tmp)
        tmp.close()

        fb_pin = None
        config = db.query(AgenteConfig).filter(
            AgenteConfig.negocio_id == negocio_id
        ).first()
        if config and config.fb_pin_cifrado:
            try:
                fb_pin = decrypt(config.fb_pin_cifrado)
            except Exception:
                pass

        bot = FacebookAgenteBot(
            cookies_file=tmp.name,
            pin=fb_pin,
            solicitar_input=solicitar_input,
        )

        _pending: dict[str, tuple[str, int]] = {}
        enviados = [0]

        def responder(thread_id: str, sender_name: str, mensajes: list) -> str | None:
            result = _preparar_respuesta(
                db=db,
                negocio_id=negocio_id,
                sender_id=f"fb_{thread_id}",
                sender_name=sender_name,
                mensajes=mensajes,
                plataforma=PlataformaConversacion.facebook,
                perfil_dict=perfil_dict,
                catalogo=catalogo,
                escalar_a_humano=False,
            )
            if result is None:
                return None
            texto, conv_id = result
            _pending[thread_id] = (texto, conv_id)
            return texto

        def on_enviado(thread_id: str, sender_name: str, texto: str) -> None:
            enviados[0] += 1
            entry = _pending.pop(thread_id, None)
            if entry:
                _confirmar_enviado(db, entry[1], entry[0])

        if not persistente:
            return bot.sincronizar(responder, on_enviado)

        # ── Persistent mode: browser stays open, MutationObserver monitors inbox ──
        from playwright.sync_api import sync_playwright

        estado_file = f"/tmp/fb_agente_estado_{negocio_id}.json"
        loop = AgenteLoop(
            bot=bot,
            generar_respuesta=responder,
            on_enviado=on_enviado,
            estado_archivo=estado_file,
            intervalo_idle=60,
            timeout_observer=30,
        )

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
            )
            bot._load_cookies(context)
            page = context.new_page()
            try:
                from playwright_stealth import Stealth as _S
                _S().apply_stealth_sync(page)
            except Exception:
                pass
            try:
                loop._inicializar_pagina(page)
                # Run the persistent loop — blocks until stop_event is set or crash
                loop._loop_principal_con_stop(page, stop_event=stop_event)
            finally:
                try:
                    browser.close()
                except Exception:
                    pass

        return enviados[0]
    finally:
        os.unlink(tmp.name)


def _sync_instagram(
    negocio_id: int,
    db: Session,
    config: AgenteConfig,
    perfil_dict: dict,
    catalogo: list,
) -> int:
    from app.bots.instagram_agente_bot import InstagramAgenteBot

    if not config.ig_cookies_cifradas:
        raise ValueError(
            "No hay cookies de Instagram. Agrégalas en Configuración → Agente de Mensajes."
        )

    cookies = json.loads(decrypt(config.ig_cookies_cifradas))

    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    try:
        json.dump(cookies, tmp)
        tmp.close()

        bot = InstagramAgenteBot(
            cookies_file=tmp.name,
            estado_archivo=f"/tmp/ig_agente_estado_{negocio_id}.json",
        )

        # conv_id cache so on_enviado can find the right record
        _pending: dict[str, tuple[str, int]] = {}  # thread_id → (texto, conv_id)

        def responder(thread_id: str, sender_name: str, mensajes: list) -> str | None:
            result = _preparar_respuesta(
                db=db,
                negocio_id=negocio_id,
                sender_id=f"ig_{thread_id}",
                sender_name=sender_name,
                mensajes=mensajes,
                plataforma=PlataformaConversacion.instagram,
                perfil_dict=perfil_dict,
                catalogo=catalogo,
                escalar_a_humano=False,
            )
            if result is None:
                return None
            texto, conv_id = result
            _pending[thread_id] = (texto, conv_id)
            return texto

        def on_enviado(thread_id: str, sender_name: str, texto: str) -> None:
            entry = _pending.pop(thread_id, None)
            if entry:
                _confirmar_enviado(db, entry[1], entry[0])

        return bot.sincronizar(responder, on_enviado)
    finally:
        os.unlink(tmp.name)


# ── Conversation processing logic ─────────────────────────────────────────────

def _preparar_respuesta(
    db: Session,
    negocio_id: int,
    sender_id: str,
    sender_name: str,
    mensajes: list,
    plataforma: PlataformaConversacion,
    perfil_dict: dict,
    catalogo: list,
    escalar_a_humano: bool = True,
) -> tuple[str, int] | None:
    """
    Prepare the AI response for a conversation WITHOUT saving the bot message to the DB.

    1. Find or create the Conversacion record.
    2. Save new client messages.
    3. Skip if we already replied last (dedup).
    4. Respect handoff mode (manual/pausado → skip).
    5. Analyze purchase intent.
    6. Generate and return (response_text, conv_id).

    The caller must call _confirmar_enviado() after a successful send.
    Returns None if the conversation should be skipped.
    """
    conv = _get_or_create_conversacion(db, negocio_id, sender_id, sender_name, plataforma)

    # Respect handoff mode
    if conv.modo_handoff == ModoHandoff.manual:
        logger.info("Hilo %s/%s saltado: Modo MANUAL (handoff)", plataforma.value, sender_id)
        return None
    if conv.modo_handoff == ModoHandoff.pausado:
        _guardar_mensajes_cliente(db, conv.id, mensajes)
        db.commit()
        logger.info("Hilo %s/%s saltado: Modo PAUSADO (handoff)", plataforma.value, sender_id)
        return None
    if conv.requiere_humano:
        logger.info("Hilo %s/%s saltado: ya escalado a humano (requiere_humano=True)", plataforma.value, sender_id)
        return None

    # Save new client messages and commit immediately — independent of whether
    # we end up sending a reply (avoids losing them if the send fails later).
    _guardar_mensajes_cliente(db, conv.id, mensajes)
    db.commit()

    # NOTE: We intentionally skip the DB-based dedup check here.
    # The bot already confirmed (by scraping the page) that the last visible
    # message is from the client before calling this function.  A stale "bot"
    # record in the DB just means a previous send attempt failed after saving —
    # we must try again.  The bot-level check (mensajes[-1].de_mi) is the
    # authoritative dedup gate.

    # Build historial from DB — authoritative, full history across sessions
    historial = _cargar_historial_db(db, conv.id)
    ultimo_mensaje = mensajes[-1]["texto"] if mensajes else ""

    # Guard: if the DB historial ends with "assistant" it means a previous run
    # saved a bot reply to the DB but the send failed (the message was never
    # actually delivered to the client).  The scraper has already confirmed the
    # last visible message on the platform is from the client, so we must
    # ensure the historial ends with a "user" turn — otherwise the LLM sees a
    # completed conversation and returns an empty string.
    if historial and historial[-1]["role"] == "assistant":
        logger.info(
            "Hilo %s/%s: historial DB termina en 'assistant' (send previo fallido). "
            "Añadiendo último mensaje del cliente al historial.",
            plataforma.value, sender_id,
        )
        historial.append({"role": "user", "content": ultimo_mensaje})

    # Detect purchase intent (only when escalation is enabled — not for autonomous agent sync)
    requiere_humano = False
    if escalar_a_humano:
        try:
            analisis = ai_service.analizar_intencion(historial, ultimo_mensaje)
            requiere_humano = analisis.get("requiere_humano", False)
        except Exception as e:
            logger.warning("analizar_intencion falló: %s", e)

    if requiere_humano:
        respuesta_texto = (
            "¡Hola! Me alegra que estés interesado 😊 "
            "En un momento te conectamos directamente con el vendedor para finalizar los detalles."
        )
        conv.requiere_humano = True
        db.flush()
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(notificar_negocio(negocio_id, {
                    "tipo": "cliente_interesado",
                    "mensaje": f"🔔 Cliente en {plataforma.value.capitalize()} quiere comprar",
                    "sender_name": sender_name,
                }))
        except Exception:
            pass
    else:
        instruccion = conv.instruccion_humano if conv.modo_handoff == ModoHandoff.asistido else None
        respuesta_texto = ai_service.responder_cliente_con_historial(
            historial=historial,
            producto={},
            perfil_negocio=perfil_dict,
            instruccion_humano=instruccion,
            catalogo=catalogo,
        )

    # NOTE: do NOT commit yet — the caller must confirm the send first.
    return respuesta_texto, conv.id


def ejecutar_persistente_fb(
    negocio_id: int,
    db: Session,
    solicitar_input=None,
    stop_event=None,
) -> int:
    """
    Inicia el agente de Facebook en modo persistente (browser abierto 24/7).
    Bloquea el hilo hasta que stop_event sea activado o se produzca un crash.
    Retorna el total de respuestas enviadas en la sesión.
    """
    config = db.query(AgenteConfig).filter(AgenteConfig.negocio_id == negocio_id).first()
    if not config:
        raise ValueError("El Agente de Mensajes no está configurado")

    perfil_dict = _build_perfil_dict(db, negocio_id)
    catalogo    = _build_catalogo(db, negocio_id)

    fb_log = AgenteSyncLog(
        negocio_id=negocio_id,
        plataforma="facebook",
        estado="ejecutando",
    )
    db.add(fb_log)
    db.commit()

    try:
        resultado = _sync_facebook(
            negocio_id, db, perfil_dict, catalogo,
            solicitar_input=solicitar_input,
            persistente=True,
            stop_event=stop_event,
        )
        fb_log.estado = "detenido"
        fb_log.respuestas_enviadas = resultado
    except Exception as e:
        logger.error("Persistent FB negocio %d: %s", negocio_id, e, exc_info=True)
        fb_log.estado = "error"
        fb_log.error_mensaje = repr(e)
        raise
    finally:
        fb_log.finalizado_en = datetime.now(timezone.utc)
        db.commit()

    return resultado


def _confirmar_enviado(db: Session, conv_id: int, respuesta_texto: str) -> None:
    """
    Persist the bot message to the DB after a confirmed successful send.
    Must be called by the platform runner only when the message was actually delivered.
    """
    db.add(MensajeConversacion(
        conversacion_id=conv_id,
        tipo="bot",
        texto=respuesta_texto,
    ))
    db.commit()
    logger.info("DB: respuesta guardada para conv_id=%d", conv_id)
