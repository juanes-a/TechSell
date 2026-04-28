import logging
import time
import httpx
from typing import List
from app.schemas.publicaciones.publicacion import MediaAttachment



logger = logging.getLogger("meta_service")

_GRAPH = "https://graph.facebook.com/v19.0"


def publicar_en_facebook(texto: str, page_id: str, token: str, imagen_url: str = None) -> str:
    """Publica en la Facebook Page. Retorna el post_id generado por Meta."""
    if imagen_url:
        url = f"{_GRAPH}/{page_id}/photos"
        payload = {"caption": texto, "url": imagen_url, "access_token": token}
    else:
        url = f"{_GRAPH}/{page_id}/feed"
        payload = {"message": texto, "access_token": token}

    resp = httpx.post(url, data=payload, timeout=15)
    data = resp.json()
    logger.info("Meta publicar_en_facebook → %s", data)

    if not resp.is_success or "id" not in data:
        error = data.get("error", {}).get("message", resp.text)
        raise RuntimeError(f"Error al publicar en Facebook: {error}")

    return data["id"]


def publicar_instagram(texto: str, imagen_url: str, ig_user_id: str, token: str) -> str:
    """Publica un Post en Instagram Business. Requiere imagen. Retorna el media_id."""
    # Paso 1: crear container
    url1 = f"{_GRAPH}/{ig_user_id}/media"
    r1 = httpx.post(url1, data={
        "image_url": imagen_url,
        "caption": texto,
        "access_token": token,
    }, timeout=20)
    data1 = r1.json()
    logger.info("Meta IG Post container → %s", data1)
    container_id = data1.get("id")
    if not container_id:
        error = data1.get("error", {}).get("message", r1.text)
        raise RuntimeError(f"Error creando container Instagram: {error}")

    # Esperar y verificar que el container está listo antes de publicar
    time.sleep(5)
    status_url = f"{_GRAPH}/{container_id}?fields=status_code&access_token={token}"
    status = httpx.get(status_url, timeout=10).json().get("status_code")
    if status != "FINISHED":
        time.sleep(5)
        status = httpx.get(status_url, timeout=10).json().get("status_code")
    if status not in ("FINISHED", None):
        raise RuntimeError(f"Container Instagram no listo: {status}")

    # Paso 2: publicar
    url2 = f"{_GRAPH}/{ig_user_id}/media_publish"
    r2 = httpx.post(url2, data={
        "creation_id": container_id,
        "access_token": token,
    }, timeout=20)
    data2 = r2.json()
    logger.info("Meta IG Post publish → %s", data2)
    media_id = data2.get("id")
    if not media_id:
        error = data2.get("error", {}).get("message", r2.text)
        raise RuntimeError(f"Error publicando en Instagram: {error}")

    return media_id


def publicar_instagram_story(texto: str, imagen_url: str, ig_user_id: str, token: str) -> str:
    """Publica una Story en Instagram Business. Retorna el media_id."""
    # Paso 1: crear container con media_type=STORIES
    url1 = f"{_GRAPH}/{ig_user_id}/media"
    r1 = httpx.post(url1, data={
        "image_url": imagen_url,
        "caption": texto[:1000],  # Stories have a character limit
        "media_type": "STORIES",
        "access_token": token,
    }, timeout=20)
    data1 = r1.json()
    logger.info("Meta IG Story container → %s", data1)
    container_id = data1.get("id")
    if not container_id:
        error = data1.get("error", {}).get("message", r1.text)
        raise RuntimeError(f"Error creando container Instagram Story: {error}")

    # Esperar y verificar que el container está listo
    time.sleep(5)
    status_url = f"{_GRAPH}/{container_id}?fields=status_code&access_token={token}"
    status = httpx.get(status_url, timeout=10).json().get("status_code")
    if status != "FINISHED":
        time.sleep(5)
        status = httpx.get(status_url, timeout=10).json().get("status_code")
    if status not in ("FINISHED", None):
        raise RuntimeError(f"Container Instagram Story no listo: {status}")

    # Paso 2: publicar
    url2 = f"{_GRAPH}/{ig_user_id}/media_publish"
    r2 = httpx.post(url2, data={
        "creation_id": container_id,
        "access_token": token,
    }, timeout=20)
    data2 = r2.json()
    logger.info("Meta IG Story publish → %s", data2)
    media_id = data2.get("id")
    if not media_id:
        error = data2.get("error", {}).get("message", r2.text)
        raise RuntimeError(f"Error publicando Instagram Story: {error}")

    return media_id


def publicar_carousel_instagram(
    media_attachments: List[MediaAttachment],
    ig_user_id: str,
    token: str,
    texto: str = "",
) -> str:
    """Publica un carrusel en Instagram Business (imágenes y/o videos). Retorna el media_id."""

    # Paso 1: crear un container por cada item del carrusel
    children_ids = []
    for item in media_attachments:
        if item.media_type == "video":
            payload = {
                "video_url": item.url,
                "media_type": "VIDEO",
                "is_carousel_item": "true",
                "access_token": token,
            }
        else:
            payload = {
                "image_url": item.url,
                "is_carousel_item": "true",
                "access_token": token,
            }
        r = httpx.post(f"{_GRAPH}/{ig_user_id}/media", data=payload, timeout=30)
        data = r.json()
        logger.info("IG Carousel item container → %s", data)
        child_id = data.get("id")
        if not child_id:
            raise RuntimeError(f"Error creando container item carrusel IG: {data.get('error', {}).get('message', r.text)}")

        # Esperar a que el container del item esté listo (especialmente necesario para videos)
        status_url = f"{_GRAPH}/{child_id}?fields=status_code&access_token={token}"
        for _ in range(30):
            time.sleep(5)
            status = httpx.get(status_url, timeout=10).json().get("status_code", "")
            if status == "FINISHED":
                break
            if status == "ERROR":
                raise RuntimeError(f"Container item carrusel IG con error: {child_id}")

        children_ids.append(child_id)

    # Paso 2: crear el container del carrusel
    r2 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(children_ids),
            "caption": texto,
            "access_token": token,
        },
        timeout=30,
    )
    data2 = r2.json()
    logger.info("IG Carousel container → %s", data2)
    carousel_id = data2.get("id")
    if not carousel_id:
        raise RuntimeError(f"Error creando container carrusel IG: {data2.get('error', {}).get('message', r2.text)}")

    # Esperar a que el carrusel esté listo
    status_url = f"{_GRAPH}/{carousel_id}?fields=status_code&access_token={token}"
    for _ in range(12):
        time.sleep(5)
        status = httpx.get(status_url, timeout=10).json().get("status_code", "")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError(f"Container carrusel IG con error")

    # Paso 3: publicar
    r3 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media_publish",
        data={"creation_id": carousel_id, "access_token": token},
        timeout=30,
    )
    data3 = r3.json()
    logger.info("IG Carousel publish → %s", data3)
    media_id = data3.get("id")
    if not media_id:
        raise RuntimeError(f"Error publicando carrusel IG: {data3.get('error', {}).get('message', r3.text)}")
    return media_id


def publicar_carousel_facebook(
    image_attachments: List[MediaAttachment],
    page_id: str,
    token: str,
    texto: str = "",
) -> str:
    """Publica un carrusel de imágenes en Facebook Page. Retorna el post_id."""

    # Paso 1: subir cada imagen sin publicar para obtener su fbid
    photo_ids = []
    for item in image_attachments:
        r = httpx.post(
            f"{_GRAPH}/{page_id}/photos",
            data={"url": item.url, "published": "false", "access_token": token},
            timeout=20,
        )
        data = r.json()
        logger.info("FB Carousel photo upload → %s", data)
        photo_id = data.get("id")
        if not photo_id:
            raise RuntimeError(f"Error subiendo foto carrusel FB: {data.get('error', {}).get('message', r.text)}")
        photo_ids.append(photo_id)

    # Paso 2: publicar el post con las fotos adjuntas
    attached_media = [{"media_fbid": pid} for pid in photo_ids]
    r2 = httpx.post(
        f"{_GRAPH}/{page_id}/feed",
        json={
            "message": texto,
            "attached_media": attached_media,
            "access_token": token,
        },
        timeout=20,
    )
    data2 = r2.json()
    logger.info("FB Carousel post → %s", data2)
    post_id = data2.get("id")
    if not post_id:
        raise RuntimeError(f"Error publicando carrusel FB: {data2.get('error', {}).get('message', r2.text)}")
    return post_id


def eliminar_publicacion_facebook(post_id: str, token: str) -> bool:
    """Elimina una publicación por su post_id. Retorna True si fue exitoso."""
    url = f"{_GRAPH}/{post_id}"
    resp = httpx.delete(
        url,
        params={"access_token": token},
        timeout=15,
    )
    data = resp.json()
    logger.info("Meta eliminar_publicacion_facebook [%s] → %s", post_id, data)
    return resp.is_success and data.get("success", False)


def enviar_mensaje_messenger(recipient_id: str, texto: str, token: str) -> bool:
    """Envía un mensaje de texto por Messenger. Retorna True si fue exitoso."""
    url = f"{_GRAPH}/me/messages"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": texto},
        "access_token": token,
    }
    resp = httpx.post(url, json=payload, timeout=15)
    data = resp.json()
    logger.info("Meta enviar_mensaje_messenger → %s", data)

    if not resp.is_success or "error" in data:
        error = data.get("error", {}).get("message", resp.text)
        logger.error("Fallo envío Messenger: %s", error)
        return False

    return True


def enviar_mensaje_instagram(recipient_id: str, texto: str, token: str, ig_user_id: str) -> bool:
    """Envía un mensaje de texto por Instagram DM. Retorna True si fue exitoso."""
    url = f"{_GRAPH}/{ig_user_id}/messages"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": texto},
        "access_token": token,
    }
    resp = httpx.post(url, json=payload, timeout=15)
    data = resp.json()
    logger.info("Meta enviar_mensaje_instagram → %s", data)

    if not resp.is_success or "error" in data:
        error = data.get("error", {}).get("message", resp.text)
        logger.error("Fallo envío Instagram DM: %s", error)
        return False

    return True


def publicar_reel_instagram(texto: str, video_url: str, ig_user_id: str, token: str) -> str:
    """Publica un Reel en Instagram Business."""
    r1 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": texto,
            "access_token": token
        },
        timeout=30
    )
    data1 = r1.json()
    logger.info("Meta IG Reel container → %s", data1)
    container_id = data1.get("id")
    if not container_id:
        raise RuntimeError(f"Error creando container Reel: {data1}")

    for attempt in range(30):
        time.sleep(10)
        status_resp = httpx.get(
            f"{_GRAPH}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=15
        )
        status_code = status_resp.json().get("status_code", "")
        logger.info("Reel container status: %s (attempt %d)", status_code, attempt + 1)
        if status_code == "FINISHED":
            break
        elif status_code == "ERROR":
            raise RuntimeError(f"Reel container error: {status_resp.json()}")

    r2 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=30
    )
    data2 = r2.json()
    logger.info("Meta IG Reel publish → %s", data2)
    if "id" not in data2:
        raise RuntimeError(f"Error publicando Reel: {data2}")
    return data2["id"]


def publicar_story_instagram(video_url: str, ig_user_id: str, token: str) -> str:
    """Publica una Story de video en Instagram Business."""
    r1 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media",
        data={
            "media_type": "STORIES",
            "video_url": video_url,
            "access_token": token
        },
        timeout=30
    )
    data1 = r1.json()
    logger.info("Meta IG Story container → %s", data1)
    container_id = data1.get("id")
    if not container_id:
        raise RuntimeError(f"Error creando container Story: {data1}")

    for attempt in range(30):
        time.sleep(10)
        status_resp = httpx.get(
            f"{_GRAPH}/{container_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=15
        )
        status_code = status_resp.json().get("status_code", "")
        logger.info("Story container status: %s (attempt %d)", status_code, attempt + 1)
        if status_code == "FINISHED":
            break
        elif status_code == "ERROR":
            raise RuntimeError(f"Story container error: {status_resp.json()}")

    r2 = httpx.post(
        f"{_GRAPH}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=30
    )
    data2 = r2.json()
    logger.info("Meta IG Story publish → %s", data2)
    if "id" not in data2:
        raise RuntimeError(f"Error publicando Story: {data2}")
    return data2["id"]

def publicar_story_facebook(video_url: str, page_id: str, token: str) -> str:
    """Publica una Story de video en Facebook Page."""
    
    # Step 1: Initialize upload session
    r1 = httpx.post(
        f"{_GRAPH}/{page_id}/video_stories",
        data={
            "upload_phase": "start",
            "access_token": token
        },
        timeout=30
    )
    data1 = r1.json()
    logger.info("FB Story init → %s", data1)
    video_id = data1.get("video_id")
    upload_url = data1.get("upload_url")
    if not video_id or not upload_url:
        raise RuntimeError(f"Error iniciando upload Story Facebook: {data1}")
    
    # Step 2: Upload video via file_url header
    r2 = httpx.post(
        upload_url,
        headers={
            "Authorization": f"OAuth {token}",
            "file_url": video_url
        },
        timeout=60
    )
    logger.info("FB Story upload → %s", r2.text[:200])
    
    # Step 3: Publish
    r3 = httpx.post(
        f"{_GRAPH}/{page_id}/video_stories",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "access_token": token
        },
        timeout=30
    )
    data3 = r3.json()
    logger.info("FB Story publish → %s", data3)
    post_id = data3.get("post_id") or data3.get("id") or video_id
    return post_id


def publicar_reel_facebook(texto: str, video_url: str, page_id: str, token: str) -> str:
    """Publica un Reel en Facebook Page. Retorna el video_id."""
    
    # Step 1: Initialize upload session
    r1 = httpx.post(
        f"{_GRAPH}/{page_id}/video_reels",
        data={
            "upload_phase": "start",
            "access_token": token
        },
        timeout=30
    )
    data1 = r1.json()
    logger.info("FB Reel init → %s", data1)
    video_id = data1.get("video_id")
    upload_url = data1.get("upload_url")
    if not video_id or not upload_url:
        raise RuntimeError(f"Error iniciando upload Reel Facebook: {data1}")
    
    # Step 2: Upload video via file_url header
    r2 = httpx.post(
        upload_url,
        headers={
            "Authorization": f"OAuth {token}",
            "file_url": video_url
        },
        timeout=60
    )
    logger.info("FB Reel upload → %s", r2.text[:200])
    
    # Step 3: Publish
    r3 = httpx.post(
        f"{_GRAPH}/{page_id}/video_reels",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "title": texto[:100] if texto else "",
            "description": texto[:500] if texto else "",
            "video_state": "PUBLISHED",
            "access_token": token
        },
        timeout=30
    )
    data3 = r3.json()
    logger.info("FB Reel publish → %s", data3)
    if not r3.is_success:
        raise RuntimeError(f"Error publicando Reel Facebook: {data3}")
    return video_id


def enviar_imagen_messenger(recipient_id: str, imagen_url: str, token: str) -> bool:
    """Envía una imagen por Messenger usando attachment. Retorna True si fue exitoso."""
    url = f"{_GRAPH}/me/messages"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {
            "attachment": {
                "type": "image",
                "payload": {
                    "url": imagen_url,
                    "is_reusable": True,
                },
            }
        },
        "access_token": token,
    }
    resp = httpx.post(url, json=payload, timeout=15)
    data = resp.json()
    logger.info("Meta enviar_imagen_messenger → %s", data)
    if not resp.is_success or "error" in data:
        error = data.get("error", {}).get("message", resp.text)
        logger.error("Fallo envío imagen Messenger: %s", error)
        return False
    return True
