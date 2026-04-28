import logging
import httpx
from app.config import settings

logger = logging.getLogger("evolution_service")


def enviar_whatsapp(instance_name: str, numero: str, texto: str) -> bool:
    """Envía un mensaje de texto vía Evolution API usando la instancia del negocio."""
    url = f"{settings.evolution_api_url}/message/sendText/{instance_name}"
    try:
        resp = httpx.post(
            url,
            json={"number": numero, "text": texto},
            headers={"apikey": settings.evolution_api_key},
            timeout=15,
        )
        logger.info("Evolution API [%s] → %s %s", instance_name, resp.status_code, numero)
        return resp.is_success
    except Exception as exc:
        logger.error("Error enviando WA [%s] a %s: %s", instance_name, numero, exc)
        return False
