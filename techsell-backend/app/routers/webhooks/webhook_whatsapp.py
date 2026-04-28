import logging
import httpx
from fastapi import APIRouter, Request
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models.mensajes.conversacion import Conversacion, MensajeConversacion, ModoHandoff, PlataformaConversacion
from app.models.negocio.perfil_negocio import PerfilNegocio
from app.models.catalogo.producto import Producto, EstadoProducto
from app.models.auth.usuario import Usuario, RolUsuario
from app.services.ia.ai_service import ai_service
from app.services.sistema.notificaciones import notificar_negocio

logger = logging.getLogger("webhook_whatsapp")

router = APIRouter(prefix="/webhook", tags=["Webhook WhatsApp"])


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
        "nombre":              producto.nombre,
        "precio":              float(producto.precio),
        "precio_negociable":   producto.precio_negociable,
        "precio_minimo":       float(producto.precio_minimo) if producto.precio_minimo else None,
        "descripcion_tecnica": producto.descripcion_tecnica,
    }


def _build_catalogo_dict(db: Session, negocio_id: int) -> list:
    productos = db.query(Producto).filter(
        Producto.negocio_id == negocio_id,
        Producto.estado == EstadoProducto.disponible,
    ).all()
    return [
        {
            "nombre":            p.nombre,
            "categoria":         p.categoria_obj.nombre if p.categoria_obj else "Sin categoría",
            "precio":            float(p.precio),
            "precio_negociable": p.precio_negociable,
            "precio_minimo":     float(p.precio_minimo) if p.precio_minimo else None,
            "descripcion":       p.descripcion_tecnica,
        }
        for p in productos
    ]


def _build_perfil_dict(db: Session, negocio_id: int | None) -> dict | None:
    if not negocio_id:
        return None
    perfil = db.query(PerfilNegocio).filter(PerfilNegocio.negocio_id == negocio_id).first()
    if not perfil:
        return None
    return {
        "nombre_negocio":       perfil.nombre_negocio,
        "descripcion":          perfil.descripcion,
        "modalidad":            perfil.modalidad.value if perfil.modalidad else None,
        "ciudad":               perfil.ciudad,
        "tono_bot":             perfil.tono_bot.value if perfil.tono_bot else "amigable",
        "acepta_nequi":         perfil.acepta_nequi,
        "acepta_daviplata":     perfil.acepta_daviplata,
        "acepta_transferencia": perfil.acepta_transferencia,
        "acepta_efectivo":      perfil.acepta_efectivo,
        "hace_domicilios":      perfil.hace_domicilios,
        "politica_garantia":    perfil.politica_garantia,
    }


def _evo_instance(instance_name: str | None) -> str:
    """Devuelve el nombre de instancia a usar, con fallback al valor global."""
    return instance_name or settings.evolution_instance


def _enviar_whatsapp(numero: str, texto: str, instance_name: str | None = None) -> bool:
    """Envía un mensaje de texto usando Evolution API."""
    inst = _evo_instance(instance_name)
    url = f"{settings.evolution_api_url}/message/sendText/{inst}"
    try:
        resp = httpx.post(
            url,
            json={"number": numero, "text": texto},
            headers={"apikey": settings.evolution_api_key},
            timeout=15,
        )
        data = resp.json()
        logger.info("Evolution API sendText → %s", data)
        return resp.is_success
    except Exception as exc:
        logger.error("Error enviando WhatsApp a %s: %s", numero, exc)
        return False


def _etiquetar_contacto(numero: str, etiqueta: str, instance_name: str | None = None) -> None:
    """Asigna una etiqueta al contacto en Evolution API."""
    inst = _evo_instance(instance_name)
    url = f"{settings.evolution_api_url}/chat/updateChatLabel/{inst}"
    try:
        httpx.post(
            url,
            json={"number": numero, "label": etiqueta},
            headers={"apikey": settings.evolution_api_key},
            timeout=10,
        )
    except Exception as exc:
        logger.error("Error etiquetando contacto %s como '%s': %s", numero, etiqueta, exc)


def _notificar_owner_whatsapp(nombre_cliente: str, ultimo_mensaje: str, nombre_producto: str | None, instance_name: str | None = None) -> None:
    """Envía notificación al número personal del dueño cuando un cliente quiere comprar."""
    if not settings.owner_whatsapp_number:
        return
    mensaje = (
        f"🔔 *Cliente interesado*\n"
        f"👤 *{nombre_cliente}*\n"
        f"💬 _{ultimo_mensaje}_\n"
        f"💻 {nombre_producto or 'Sin producto específico'}\n\n"
        f"Responde desde el panel: http://localhost:5173/negocio/mensajes"
    )
    _enviar_whatsapp(settings.owner_whatsapp_number, mensaje, instance_name)


# ══════════════════════════════════════════════════════════════════════
# POST /webhook/whatsapp
# ══════════════════════════════════════════════════════════════════════

@router.post("/whatsapp")
async def recibir_evento_whatsapp(request: Request):
    body = await request.json()
    event = body.get("event")
    instance_name: str = body.get("instance", "")
    logger.info("=== WEBHOOK WA RECIBIDO === event=%s instance=%s", event, instance_name)

    # Actualizar estado de conexión cuando WhatsApp se conecta/desconecta
    if event == "connection.update":
        await _manejar_conexion_wa(body, instance_name)
        return {"status": "ok"}

    # Solo procesar mensajes entrantes
    if event != "messages.upsert":
        return {"status": "ignored"}

    data = body.get("data", {})
    key = data.get("key", {})

    # Ignorar mensajes propios
    if key.get("fromMe", False):
        return {"status": "ignored_own"}

    remote_jid: str = key.get("remoteJid", "")

    # Ignorar grupos
    if remote_jid.endswith("@g.us"):
        return {"status": "ignored_group"}

    db: Session = SessionLocal()
    try:
        await _procesar_mensaje_wa(db, data, remote_jid, instance_name)
    finally:
        db.close()

    return {"status": "ok"}


async def _manejar_conexion_wa(body: dict, instance_name: str) -> None:
    """Actualiza whatsapp_connected y whatsapp_number cuando el estado cambia."""
    if not instance_name:
        return
    data = body.get("data", {})
    state = data.get("state", "")
    if not state:
        return

    db: Session = SessionLocal()
    try:
        negocio = db.query(Usuario).filter(
            Usuario.whatsapp_instance == instance_name
        ).first()
        if not negocio:
            return

        connected = state == "open"
        negocio.whatsapp_connected = connected

        if connected:
            # Evolution API puede enviar el número en data.me.id o wuid
            raw_number = (
                data.get("me", {}).get("id", "")
                or data.get("wuid", "")
            )
            number = raw_number.split("@")[0] if raw_number else None
            if number:
                negocio.whatsapp_number = number

        db.commit()
        logger.info("Instancia '%s' → estado: %s", instance_name, state)
    finally:
        db.close()


async def _procesar_mensaje_wa(db: Session, data: dict, remote_jid: str, instance_name: str = "") -> None:
    # Extraer sender_id limpio (sin sufijo de WhatsApp)
    sender_id = remote_jid.replace("@s.whatsapp.net", "")
    nombre_cliente: str = data.get("pushName", "") or ""

    # Extraer texto — puede venir en distintos campos según el tipo de mensaje
    message = data.get("message", {})
    texto: str = (
        message.get("conversation")
        or message.get("extendedTextMessage", {}).get("text", "")
        or ""
    ).strip()

    if not texto:
        logger.info("Mensaje de %s sin texto — ignorado", sender_id)
        return

    logger.info("WA mensaje de %s (%s) [inst=%s]: %s", sender_id, nombre_cliente, instance_name, texto)

    # Buscar negocio por nombre de instancia (multi-negocio)
    negocio = None
    if instance_name:
        negocio = (
            db.query(Usuario)
            .filter(Usuario.whatsapp_instance == instance_name, Usuario.activo == True)
            .first()
        )
    # Fallback: primer negocio activo (compatibilidad con instancia única)
    if not negocio:
        negocio = (
            db.query(Usuario)
            .filter(Usuario.rol == RolUsuario.negocio, Usuario.activo == True)
            .first()
        )
    negocio_id = negocio.id if negocio else None

    # Buscar o crear conversación
    conversacion = db.query(Conversacion).filter(
        Conversacion.sender_id == sender_id,
        Conversacion.plataforma == PlataformaConversacion.whatsapp,
        Conversacion.activa == True,
    ).first()

    es_nueva_conversacion = False
    if not conversacion:
        conversacion = Conversacion(
            negocio_id=negocio_id,
            sender_id=sender_id,
            nombre_cliente=nombre_cliente or None,
            plataforma=PlataformaConversacion.whatsapp,
            producto_id=None,
        )
        db.add(conversacion)
        db.commit()
        db.refresh(conversacion)
        es_nueva_conversacion = True

    # Guardar mensaje del cliente
    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="cliente",
        texto=texto,
    ))
    db.commit()

    # Etiquetar como 'nuevo' si es el primer mensaje
    if es_nueva_conversacion:
        _etiquetar_contacto(sender_id, "nuevo", instance_name)

    # Modo manual o pausado — no responder automáticamente
    if conversacion.modo_handoff == ModoHandoff.manual:
        logger.info("Conversación %d en modo manual — sin respuesta automática", conversacion.id)
        return

    if conversacion.modo_handoff == ModoHandoff.pausado:
        logger.info("Conversación %d en modo pausado — mensaje guardado sin respuesta", conversacion.id)
        return

    # ── Detección inteligente de intención ──────────────────────────────
    historial = _build_historial(db, conversacion.id)
    intencion = ai_service.analizar_intencion(historial, texto)
    requiere_humano = intencion.get("requiere_humano", False)

    if requiere_humano:
        respuesta_texto = (
            "¡Hola! Me alegra que estés interesado 😊 "
            "Voy a conectarte con el vendedor para coordinar los detalles. "
            "Te escribe en breve 👌"
        )
    else:
        perfil_dict = _build_perfil_dict(db, conversacion.negocio_id)

        if conversacion.producto_id:
            producto_dict = _build_producto_dict(db, conversacion.producto_id)
            catalogo = None
        else:
            producto_dict = {}
            catalogo = _build_catalogo_dict(db, negocio_id) if negocio_id else []

        instruccion = (
            conversacion.instruccion_humano
            if conversacion.modo_handoff == ModoHandoff.asistido
            else None
        )

        respuesta_texto = ai_service.responder_cliente_con_historial(
            historial,
            producto_dict,
            perfil_negocio=perfil_dict,
            instruccion_humano=instruccion,
            catalogo=catalogo,
        )

    # Guardar respuesta del bot
    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="bot",
        texto=respuesta_texto,
    ))

    if requiere_humano:
        conversacion.requiere_humano = True

        # Etiquetar como 'comprador'
        _etiquetar_contacto(sender_id, "comprador", instance_name)

        # Notificar al panel del negocio en tiempo real
        if negocio_id:
            nombre_producto = None
            if conversacion.producto_id:
                prod = db.query(Producto).filter(Producto.id == conversacion.producto_id).first()
                nombre_producto = prod.nombre if prod else None

            await notificar_negocio(negocio_id, {
                "tipo":            "cliente_interesado",
                "mensaje":         f"🔔 Cliente de WhatsApp quiere comprar — {nombre_cliente or sender_id}",
                "conversacion_id": conversacion.id,
                "cliente":         nombre_cliente or sender_id,
                "producto":        nombre_producto,
            })

            # Notificar al dueño por WhatsApp personal usando la misma instancia
            _notificar_owner_whatsapp(
                nombre_cliente or sender_id,
                texto,
                nombre_producto,
                instance_name,
            )

    db.commit()

    # Enviar respuesta por WhatsApp usando la instancia que recibió el mensaje
    enviado = _enviar_whatsapp(sender_id, respuesta_texto, instance_name)
    logger.info("WA respuesta a %s [inst=%s]: %s", sender_id, instance_name, "OK" if enviado else "FALLÓ")
