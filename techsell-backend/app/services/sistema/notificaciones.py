import json
import logging
from fastapi import WebSocket

logger = logging.getLogger("notificaciones")

# negocio_id (int) → WebSocket activo del panel
conexiones_activas: dict[int, WebSocket] = {}


async def notificar_negocio(negocio_id: int, mensaje: dict) -> bool:
    """
    Envía un mensaje JSON por WebSocket al panel del negocio.
    Devuelve True si la conexión estaba activa, False si no.
    """
    ws = conexiones_activas.get(negocio_id)
    if not ws:
        logger.debug("Negocio %d sin conexión activa — notificación ignorada", negocio_id)
        return False
    try:
        await ws.send_text(json.dumps(mensaje, ensure_ascii=False))
        logger.info("Notificación enviada a negocio %d: %s", negocio_id, mensaje.get("tipo"))
        return True
    except Exception as exc:
        logger.warning("Error enviando notificación a negocio %d: %s", negocio_id, exc)
        conexiones_activas.pop(negocio_id, None)
        return False
