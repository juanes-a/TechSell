import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models.mensajes.conversacion import Conversacion, MensajeConversacion, ModoHandoff, PlataformaConversacion
from app.models.catalogo.producto import Producto, EstadoProducto
from app.models.negocio.perfil_negocio import PerfilNegocio
from app.models.auth.usuario import Usuario, RolUsuario
from app.schemas.mensajes.conversacion import (
    ConversacionCrear, ConversacionRespuesta, RespuestaBot,
    CambiarModoBody, InstruccionBody, MensajeHumanoBody,
)
from app.services.ia.ai_service import ai_service
from app.services.sistema.audit_service import registrar as audit
from app.services.canales.evolution_service import enviar_whatsapp
from app.services.sistema.notificaciones import notificar_negocio

router = APIRouter(prefix="/api/v1/conversaciones", tags=["Conversaciones"])


def _query_conv_propia(db: Session, conv_id: int, usuario: Usuario) -> Conversacion | None:
    q = db.query(Conversacion).filter(Conversacion.id == conv_id)
    if usuario.rol != RolUsuario.superadmin:
        q = q.filter(Conversacion.negocio_id == usuario.id)
    return q.first()


def _build_producto_dict(db: Session, producto_id: int | None) -> dict:
    if not producto_id:
        return {}
    producto = db.query(Producto).filter(Producto.id == producto_id).first()
    if not producto:
        return {}
    return {
        "nombre":            producto.nombre,
        "precio":            float(producto.precio),
        "precio_negociable": producto.precio_negociable,
        "precio_minimo":     float(producto.precio_minimo) if producto.precio_minimo else None,
        "descripcion_tecnica": producto.descripcion_tecnica,
    }


def _build_catalogo_dict(db: Session, negocio_id: int) -> list:
    productos = db.query(Producto).filter(
        Producto.negocio_id == negocio_id,
        Producto.estado == EstadoProducto.disponible,
    ).all()
    return [
        {
            "nombre":           p.nombre,
            "categoria":        p.categoria_obj.nombre if p.categoria_obj else "Sin categoría",
            "precio":           float(p.precio),
            "precio_negociable": p.precio_negociable,
            "precio_minimo":    float(p.precio_minimo) if p.precio_minimo else None,
            "descripcion":      p.descripcion_tecnica,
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
        "barrio":               perfil.barrio,
        "direccion":            perfil.direccion,
        "horario_atencion":     perfil.horario_atencion,
        "telefono":             perfil.telefono,
        "whatsapp":             perfil.whatsapp,
        "acepta_nequi":         perfil.acepta_nequi,
        "acepta_daviplata":     perfil.acepta_daviplata,
        "acepta_transferencia": perfil.acepta_transferencia,
        "acepta_efectivo":      perfil.acepta_efectivo,
        "acepta_credito":       perfil.acepta_credito,
        "hace_domicilios":      perfil.hace_domicilios,
        "costo_domicilio":      float(perfil.costo_domicilio) if perfil.costo_domicilio else None,
        "politica_garantia":    perfil.politica_garantia,
        "politica_devolucion":  perfil.politica_devolucion,
        "tono_bot":             perfil.tono_bot.value if perfil.tono_bot else "amigable",
        "preguntas_frecuentes": perfil.preguntas_frecuentes,
    }


def _build_historial(db: Session, conv_id: int) -> list:
    """
    Construye el historial para la IA.
    Excluye mensajes tipo 'instruccion' (internos del dueño).
    Mapea 'cliente' → 'user', 'bot'/'humano' → 'assistant'.
    """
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
        {
            "role":    "user" if m.tipo == "cliente" else "assistant",
            "content": m.texto,
        }
        for m in mensajes
    ]


# ══════════════════════════════════════════════════════════════════════
# POST /mensaje
# ══════════════════════════════════════════════════════════════════════

@router.post("/mensaje", response_model=RespuestaBot)
async def enviar_mensaje(
    datos: ConversacionCrear,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    negocio_id = current_user.id if current_user.rol != RolUsuario.superadmin else None

    conversacion = db.query(Conversacion).filter(
        Conversacion.sender_id == datos.sender_id,
        Conversacion.plataforma == datos.plataforma,
        Conversacion.activa == True,
        Conversacion.negocio_id == negocio_id,
    ).first()

    if not conversacion:
        conversacion = Conversacion(
            negocio_id=negocio_id,
            sender_id=datos.sender_id,
            nombre_cliente=datos.nombre_cliente,
            plataforma=datos.plataforma,
            producto_id=datos.producto_id,
        )
        db.add(conversacion)
        db.commit()
        db.refresh(conversacion)

    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="cliente",
        texto=datos.mensaje,
    ))
    db.commit()

    # ── Modo MANUAL: el dueño responde, la IA no interviene ────────────
    if conversacion.modo_handoff == ModoHandoff.manual:
        db.commit()
        return RespuestaBot(
            conversacion_id=conversacion.id,
            respuesta=None,
            requiere_humano=conversacion.requiere_humano,
            esperando_humano=True,
        )

    # ── Historial y detección inteligente de intención ──────────────────
    historial = _build_historial(db, conversacion.id)
    intencion = ai_service.analizar_intencion(historial, datos.mensaje)
    requiere_humano = intencion.get("requiere_humano", False)

    if requiere_humano:
        respuesta_texto = (
            "¡Hola! Me alegra que estés interesado 😊 "
            "Voy a conectarte con el vendedor ahora mismo para coordinar los detalles. "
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

        # ── Modo ASISTIDO: IA usa instrucción del dueño como guía ──────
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

    db.add(MensajeConversacion(
        conversacion_id=conversacion.id,
        tipo="bot",
        texto=respuesta_texto,
    ))

    if requiere_humano:
        conversacion.requiere_humano = True

        # Notificar al panel del negocio en tiempo real
        if conversacion.negocio_id:
            nombre_producto = None
            if conversacion.producto_id:
                prod = db.query(Producto).filter(Producto.id == conversacion.producto_id).first()
                nombre_producto = prod.nombre if prod else None

            await notificar_negocio(conversacion.negocio_id, {
                "tipo":             "cliente_interesado",
                "mensaje":          f"🔔 ¡Jefe! El cliente {conversacion.nombre_cliente or 'desconocido'} quiere comprar {nombre_producto or 'un producto'}",
                "conversacion_id":  conversacion.id,
                "cliente":          conversacion.nombre_cliente,
                "producto":         nombre_producto,
            })

    db.commit()

    return RespuestaBot(
        conversacion_id=conversacion.id,
        respuesta=respuesta_texto,
        requiere_humano=requiere_humano,
        esperando_humano=False,
    )


# ══════════════════════════════════════════════════════════════════════
# PUT /{id}/modo
# ══════════════════════════════════════════════════════════════════════

@router.put("/{conversacion_id}/modo", response_model=ConversacionRespuesta)
def cambiar_modo(
    conversacion_id: int,
    body: CambiarModoBody,
    request: Request,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    conv = _query_conv_propia(db, conversacion_id, current_user)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    conv.modo_handoff = body.modo
    audit(db, "handoff.change", negocio_id=current_user.id,
          recurso=f"conversacion:{conversacion_id}",
          detalle=f"modo → {body.modo.value}", request=request)
    db.commit()
    db.refresh(conv)

    # Etiquetar como 'en_espera' en Evolution API si la conv es de WhatsApp y se pausó
    if body.modo == ModoHandoff.pausado and conv.plataforma.value == "whatsapp":
        url = f"{settings.evolution_api_url}/chat/updateChatLabel/{settings.evolution_instance}"
        try:
            httpx.post(
                url,
                json={"number": conv.sender_id, "label": "en_espera"},
                headers={"apikey": settings.evolution_api_key},
                timeout=10,
            )
        except Exception:
            pass  # No bloquear si falla el etiquetado

    return conv


# ══════════════════════════════════════════════════════════════════════
# POST /{id}/instruccion
# ══════════════════════════════════════════════════════════════════════

@router.post("/{conversacion_id}/instruccion", response_model=RespuestaBot)
def enviar_instruccion(
    conversacion_id: int,
    body: InstruccionBody,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    conv = _query_conv_propia(db, conversacion_id, current_user)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")

    # Guardar instrucción como mensaje interno
    db.add(MensajeConversacion(
        conversacion_id=conv.id,
        tipo="instruccion",
        texto=body.instruccion,
    ))
    db.commit()

    perfil_dict = _build_perfil_dict(db, conv.negocio_id)

    # Obtener el último mensaje del cliente para contexto
    ultimo_msg = (
        db.query(MensajeConversacion)
        .filter(
            MensajeConversacion.conversacion_id == conv.id,
            MensajeConversacion.tipo == "cliente",
        )
        .order_by(MensajeConversacion.creado_en.desc())
        .first()
    )
    ultimo_mensaje_cliente = ultimo_msg.texto if ultimo_msg else ""

    respuesta_texto = ai_service.ejecutar_instruccion(
        body.instruccion,
        perfil_dict,
        ultimo_mensaje_cliente,
    )

    # Limpiar caracteres extraños al inicio de la respuesta
    respuesta_texto = respuesta_texto.strip()
    if respuesta_texto.startswith(','):
        respuesta_texto = respuesta_texto[1:].strip()

    # Si la IA devuelve vacío, respuesta por defecto
    if not respuesta_texto:
        respuesta_texto = "Entendido, en un momento te confirmo esa información 😊"

    db.add(MensajeConversacion(
        conversacion_id=conv.id,
        tipo="bot",
        texto=respuesta_texto,
    ))
    conv.instruccion_humano = None
    db.commit()

    if conv.plataforma.value == "whatsapp" and conv.negocio_id:
        negocio = db.query(Usuario).filter(Usuario.id == conv.negocio_id).first()
        if negocio and negocio.whatsapp_instance:
            enviar_whatsapp(negocio.whatsapp_instance, conv.sender_id, respuesta_texto)

    return RespuestaBot(
        conversacion_id=conv.id,
        respuesta=respuesta_texto,
        requiere_humano=conv.requiere_humano,
        esperando_humano=False,
    )


# ══════════════════════════════════════════════════════════════════════
# POST /{id}/mensaje-humano
# ══════════════════════════════════════════════════════════════════════

@router.post("/{conversacion_id}/mensaje-humano", response_model=RespuestaBot)
def enviar_mensaje_humano(
    conversacion_id: int,
    body: MensajeHumanoBody,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    """
    El dueño responde directamente al cliente (modo manual).
    Se guarda con tipo='humano' y no pasa por la IA.
    """
    conv = _query_conv_propia(db, conversacion_id, current_user)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")

    db.add(MensajeConversacion(
        conversacion_id=conv.id,
        tipo="humano",
        texto=body.texto,
    ))
    db.commit()

    # Enviar por WhatsApp si la conversación es de esa plataforma
    if conv.plataforma == PlataformaConversacion.whatsapp:
        negocio = db.query(Usuario).filter(Usuario.id == conv.negocio_id).first()
        if negocio and negocio.whatsapp_instance:
            enviar_whatsapp(negocio.whatsapp_instance, conv.sender_id, body.texto)

    return RespuestaBot(
        conversacion_id=conv.id,
        respuesta=body.texto,
        requiere_humano=conv.requiere_humano,
        esperando_humano=conv.modo_handoff == ModoHandoff.manual,
    )


# ══════════════════════════════════════════════════════════════════════
# GET endpoints existentes
# ══════════════════════════════════════════════════════════════════════

@router.get("/", response_model=List[ConversacionRespuesta])
def listar_conversaciones(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Conversacion).order_by(Conversacion.creado_en.desc())
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Conversacion.negocio_id == current_user.id)
    return q.all()


@router.get("/pendientes", response_model=List[ConversacionRespuesta])
def listar_pendientes(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    q = db.query(Conversacion).filter(
        Conversacion.requiere_humano == True,
        Conversacion.activa == True,
    ).order_by(Conversacion.creado_en.desc())
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Conversacion.negocio_id == current_user.id)
    return q.all()


@router.get("/{conversacion_id}", response_model=ConversacionRespuesta)
def obtener_conversacion(
    conversacion_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    conv = _query_conv_propia(db, conversacion_id, current_user)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")
    return conv
