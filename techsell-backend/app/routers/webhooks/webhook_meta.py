import hashlib
import hmac
import json
import logging
from fastapi import APIRouter, Request, Query, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal  # noqa: F401 — usado en recibir_evento
from app.models.mensajes.conversacion import Conversacion, MensajeConversacion, ModoHandoff, PlataformaConversacion
from app.models.canales.meta_config import MetaConfig
from app.models.negocio.perfil_negocio import PerfilNegocio
from app.models.catalogo.producto import Producto
from app.models.auth.usuario import Usuario
from app.services.ia.ai_service import ai_service
from app.services.canales.meta_service import enviar_mensaje_messenger, enviar_mensaje_instagram
from app.services.sistema.notificaciones import notificar_negocio

logger = logging.getLogger("webhook_meta")

router = APIRouter(prefix="/webhook", tags=["Webhook Meta"])

PALABRAS_COMPRA = [
    "reservar", "reserva", "apartar", "comprar", "compra",
    "pagar", "anticipo", "negocio", "lo quiero", "me lo llevo",
    "trato", "precio final",
]


def _detectar_compra(texto: str) -> bool:
    return any(p in texto.lower() for p in PALABRAS_COMPRA)


def _build_historial(db: Session, conv_id: int) -> list:
    mensajes = (
        db.query(MensajeConversacion)
        .filter(
            MensajeConversacion.conversacion_id == conv_id,
            MensajeConversacion.tipo != "instruccion",
        )
        .order_by(MensajeConversacion.creado_en)
        .all()
    )
    return [
        {"role": "user" if m.tipo == "cliente" else "assistant", "content": m.texto}
        for m in mensajes
    ]


def _build_producto_dict(db: Session, producto_id: int | None) -> dict:
    if not producto_id:
        return {}
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        return {}
    return {
        "nombre": producto.nombre,
        "precio": float(producto.precio),
        "precio_negociable": producto.precio_negociable,
        "precio_minimo": float(producto.precio_minimo) if producto.precio_minimo else None,
        "descripcion_tecnica": producto.descripcion_tecnica,
    }


def _build_perfil_dict(db: Session, negocio_id: int | None) -> dict | None:
    if not negocio_id:
        return None
    perfil = db.query(PerfilNegocio).filter(PerfilNegocio.negocio_id == negocio_id).first()
    if not perfil:
        return None
    return {
        "nombre_negocio": perfil.nombre_negocio,
        "descripcion": perfil.descripcion,
        "modalidad": perfil.modalidad.value if perfil.modalidad else None,
        "ciudad": perfil.ciudad,
        "tono_bot": perfil.tono_bot.value if perfil.tono_bot else "amigable",
        "acepta_nequi": perfil.acepta_nequi,
        "acepta_daviplata": perfil.acepta_daviplata,
        "acepta_transferencia": perfil.acepta_transferencia,
        "acepta_efectivo": perfil.acepta_efectivo,
        "hace_domicilios": perfil.hace_domicilios,
        "politica_garantia": perfil.politica_garantia,
    }


@router.get("/meta")
def verificar_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_webhook_verify_token:
        logger.info("Webhook de Meta verificado correctamente")
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Token de verificación inválido")


def _verificar_firma_meta(raw_body: bytes, signature_header: str | None) -> bool:
    """Verifica la firma HMAC-SHA256 enviada por Meta en X-Hub-Signature-256."""
    app_secret = settings.meta_app_secret
    if not app_secret:
        logger.error(
            "META_APP_SECRET no configurado — rechazando webhook entrante. "
            "Define META_APP_SECRET en .env para habilitar el webhook."
        )
        return False  # Sin secret configurado, rechazar siempre (no aceptar a ciegas)
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)


@router.post("/meta")
async def recibir_evento(request: Request):
    raw_body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not _verificar_firma_meta(raw_body, signature):
        raise HTTPException(status_code=403, detail="Firma de webhook inválida")
    body = json.loads(raw_body)
    logger.info("=== WEBHOOK RECIBIDO === object=%s", body.get("object"))

    object_type = body.get("object")
    logger.info("=== OBJECT TYPE: %s ===", object_type)

    # Task 2 — aceptar "page" (Facebook) e "instagram"
    if object_type not in ("page", "instagram"):
        logger.info("=== IGNORADO por object != page|instagram ===")
        return {"status": "ignored"}

    plataforma = (
        PlataformaConversacion.instagram
        if object_type == "instagram"
        else PlataformaConversacion.facebook
    )

    db: Session = SessionLocal()
    try:
        for entry in body.get("entry", []):
            page_id: str = entry.get("id", "")
            for event in entry.get("messaging", []):
                await _procesar_mensaje(db, event, plataforma=plataforma, page_id=page_id)
    finally:
        db.close()

    return {"status": "ok"}


async def _procesar_mensaje(
    db: Session,
    event: dict,
    *,
    plataforma: PlataformaConversacion = PlataformaConversacion.facebook,
    page_id: str = "",
) -> None:
    sender_id: str = event.get("sender", {}).get("id", "")
    message = event.get("message", {})
    texto: str = message.get("text", "").strip()

    if not sender_id or not texto:
        return

    logger.info("Mensaje de %s [%s]: %s", sender_id, plataforma.value, texto)

    # Task 3 — buscar negocio por meta_page_id; fallback al primero activo
    negocio = None
    if page_id:
        negocio = db.query(Usuario).filter(
            Usuario.meta_page_id == page_id,
            Usuario.activo == True,
        ).first()
        if not negocio:
            logger.warning("No negocio mapped to page_id %s, using fallback", page_id)
    if not negocio:
        negocio = db.query(Usuario).filter(
            Usuario.rol == "negocio",
            Usuario.activo == True,
        ).first()
    negocio_id = negocio.id if negocio else None

    # Buscar o crear conversación
    conversacion = db.query(Conversacion).filter(
        Conversacion.sender_id == sender_id,
        Conversacion.plataforma == plataforma,
        Conversacion.activa == True,
    ).first()

    if not conversacion:
        conversacion = Conversacion(
            negocio_id=negocio_id,
            sender_id=sender_id,
            plataforma=plataforma,
            producto_id=None,
        )
        db.add(conversacion)
        db.commit()
        db.refresh(conversacion)

    # Guardar mensaje del cliente
    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="cliente",
        texto=texto,
    ))
    db.commit()

    # Modo manual o pausado — no responder
    if conversacion.modo_handoff == ModoHandoff.manual:
        return

    if conversacion.modo_handoff == ModoHandoff.pausado:
        logger.info("Conversación %d en modo pausado — mensaje guardado sin respuesta", conversacion.id)
        return

    # Detectar intención de compra
    requiere_humano = _detectar_compra(texto)

    if requiere_humano:
        respuesta_texto = (
            "¡Hola! Me alegra que estés interesado 😊 "
            "Voy a conectarte con el vendedor para coordinar los detalles. "
            "Te escribe en breve 👌"
        )
    else:
        historial = _build_historial(db, conversacion.id)
        producto_dict = _build_producto_dict(db, conversacion.producto_id)
        perfil_dict = _build_perfil_dict(db, conversacion.negocio_id)
        instruccion = conversacion.instruccion_humano if conversacion.modo_handoff == ModoHandoff.asistido else None

        respuesta_texto = ai_service.responder_cliente_con_historial(
            historial, producto_dict,
            perfil_negocio=perfil_dict,
            instruccion_humano=instruccion,
        )

    # Guardar respuesta
    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="bot",
        texto=respuesta_texto,
    ))

    if requiere_humano:
        conversacion.requiere_humano = True
        if negocio_id:
            await notificar_negocio(negocio_id, {
                "tipo": "cliente_interesado",
                "mensaje": f"🔔 Cliente de {plataforma.value.capitalize()} quiere comprar",
                "conversacion_id": conversacion.id,
            })

    db.commit()

    # Resolver credenciales desde MetaConfig del negocio (sin fallback a .env)
    if not negocio_id:
        logger.warning("No hay negocio asignado a esta conversación — mensaje no enviado")
        return

    meta_cfg = db.query(MetaConfig).filter(MetaConfig.negocio_id == negocio_id).first()
    if not meta_cfg:
        logger.warning("negocio_id=%d no tiene MetaConfig — mensaje no enviado", negocio_id)
        return

    if plataforma == PlataformaConversacion.instagram:
        access_token   = meta_cfg.ig_access_token or ""
        ig_user_id_val = meta_cfg.ig_user_id or ""
        if not access_token or not ig_user_id_val:
            logger.warning("negocio_id=%d: credenciales de Instagram incompletas — mensaje no enviado", negocio_id)
            return
        enviado = enviar_mensaje_instagram(sender_id, respuesta_texto, token=access_token, ig_user_id=ig_user_id_val)
    else:
        access_token = meta_cfg.page_access_token or ""
        if not access_token:
            logger.warning("negocio_id=%d: page_access_token vacío — mensaje no enviado", negocio_id)
            return
        enviado = enviar_mensaje_messenger(sender_id, respuesta_texto, token=access_token)

    logger.info("Mensaje enviado a %s [%s]: %s", sender_id, plataforma.value, "OK" if enviado else "FALLÓ")