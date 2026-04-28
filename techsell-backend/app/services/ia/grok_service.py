import logging
import httpx
import time
from typing import Optional
from fastapi import HTTPException
from app.config import settings
from app.services.media.cloudinary_service import subir_foto, subir_video
from app.services.ia.ai_service import ai_service
import asyncio

logger = logging.getLogger("grok_service")

XAI_BASE_URL = "https://api.x.ai/v1"


def generate_prompt(idea_usuario: str, producto_dict: dict, modo: str = "llamativo") -> str:
    """
    Usa Groq para convertir la idea del usuario en un prompt técnico profesional
    en inglés optimizado para Grok image/video generation.

    Modos disponibles:
    - llamativo: Contenido viral, explosivo, cinematográfico
    - informativo: Anuncio limpio con specs y precio
    - lifestyle: Personas reales usando el producto
    - conceptual: Abstracto, artístico, metafórico
    """
    if not settings.groq_api_key:
        raise HTTPException(status_code=400, detail="Groq API key no configurada")

    # System prompts for each mode
    system_prompts = {
        "llamativo": """You are a viral marketing expert for Colombian social media.
Create a Grok image generation prompt that produces EXPLOSIVE, VIRAL content.

RULES:
- NEVER include prices or technical specifications
- Focus on: dramatic visual effects, vibrant neon colors, cinematic lighting, epic composition
- The product must look aspirational, not like a catalog
- Style: between a luxury magazine and a movie poster
- Add dramatic text overlays in Spanish
- Reply ONLY with the English prompt, max 150 words""",

        "informativo": """You are a product marketing specialist.
Create a Grok image generation prompt for a clean, informative advertisement.

RULES:
- Include product name, key specs and price prominently
- Clean, professional layout with clear text hierarchy
- White or neutral background to highlight the product
- Text overlay must show: product name, main specs, price in COP
- Style: Apple-like minimalism meets Colombian market
- Reply ONLY with the English prompt, max 150 words""",

        "lifestyle": """You are a lifestyle photography director.
Create a Grok image generation prompt showing real people enjoying this product in everyday Colombian life.

RULES:
- Show a real person (25-35 years old, Colombian appearance) naturally using the product
- Settings: trendy café, modern office, rooftop, park, home
- Emotion: genuine happiness, satisfaction, productivity
- Natural lighting, candid photography style
- The product is present but not the only focus
- Warm, authentic, relatable atmosphere
- Reply ONLY with the English prompt, max 150 words""",

        "conceptual": """You are an avant-garde creative director.
Create a Grok image generation prompt that uses the product as a symbol or metaphor — abstract, artistic, thought-provoking.

RULES:
- The product represents something bigger (freedom, power, creativity)
- Use surreal or metaphorical visual elements
- Examples: city inside a phone screen, hands holding light, laptop opening to reveal a universe, phone as a portal
- Dramatic, artistic, museum-quality composition
- Emotion over information — make people FEEL something
- Spanish text overlay with a powerful short phrase (5 words max)
- Reply ONLY with the English prompt, max 150 words"""
    }

    # Get system prompt for the selected mode
    system_prompt = system_prompts.get(modo, system_prompts["llamativo"])

    # Build user message
    user_message = f"""Product: {producto_dict.get('nombre', '')} - {producto_dict.get('marca', '')} {producto_dict.get('modelo', '')}
Price: ${producto_dict.get('precio', '')} COP
Description: {producto_dict.get('descripcion_tecnica', '')}
User's idea: {idea_usuario}"""

    try:
        # Use the AI service's chat method
        response = ai_service.client.chat.completions.create(
            model=settings.ai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7,
            max_tokens=500
        )
        prompt_generado = response.choices[0].message.content.strip()
        logger.info(f"Prompt generado (modo: {modo}): {prompt_generado[:100]}...")
        return prompt_generado
    except Exception as e:
        logger.error(f"Error generando prompt con AI: {e}")
        raise HTTPException(status_code=500, detail=f"Error generando prompt: {str(e)}")


async def generate_image(prompt: str, imagen_base_url: str, formato: str = "post",
                         negocio_id=None, producto_id=None) -> tuple[str, float]:
    """
    Genera una imagen usando Grok API.
    - Con imagen base: usa /images/edits (image-to-image)
    - Sin imagen base: usa /images/generations (text-to-image)
    - formato: "post" (1:1) | "story" (9:16) | "reel" (9:16)
    Retorna tupla: (URL de Cloudinary, costo en USD)
    """
    if not settings.xai_api_key:
        raise HTTPException(
            status_code=400,
            detail="Configura tu API key de xAI en las variables de entorno"
        )

    # Adjust prompt for vertical formats
    if formato in ["story", "reel"]:
        prompt = prompt + ", vertical 9:16 aspect ratio, portrait orientation, mobile screen format, tall image"

    headers = {
        "Authorization": f"Bearer {settings.xai_api_key}",
        "Content-Type": "application/json"
    }

    if imagen_base_url:
        endpoint = f"{XAI_BASE_URL}/images/edits"
        payload = {
            "model": "grok-imagine-image",
            "prompt": prompt,
            "image": {
                "url": imagen_base_url
            }
        }
        logger.info(f"Usando IMAGE-TO-IMAGE con base: {imagen_base_url[:80]}...")
    else:
        endpoint = f"{XAI_BASE_URL}/images/generations"
        payload = {
            "model": "grok-imagine-image",
            "prompt": prompt,
            "n": 1,
            "response_format": "url"
        }
        logger.info("Usando TEXT-TO-IMAGE (sin imagen base)")

    try:
        logger.info(f"Llamando a Grok API con prompt: {prompt[:100]}...")
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                endpoint,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            data = response.json()
            logger.info(f"Respuesta de Grok: {data}")

            if "data" not in data or len(data["data"]) == 0:
                raise HTTPException(status_code=500, detail="No se generó ninguna imagen")

            image_url = data["data"][0]["url"]
            logger.info(f"Imagen generada en: {image_url}")

            cost_usd = 0.0
            if "usage" in data and "cost_in_usd_ticks" in data["usage"]:
                cost_in_ticks = data["usage"]["cost_in_usd_ticks"]
                cost_usd = cost_in_ticks / 10_000_000_000
                logger.info(f"Costo: ${cost_usd:.6f} USD ({cost_in_ticks} ticks)")

            image_response = await client.get(image_url)
            image_response.raise_for_status()
            image_bytes = image_response.content

            cloudinary_url = subir_foto(
                image_bytes,
                f"img_{int(time.time())}",
                negocio_id=negocio_id,
                producto_id=producto_id,
            )
            logger.info(f"Imagen subida a Cloudinary: {cloudinary_url}")

            return cloudinary_url, cost_usd

    except httpx.HTTPStatusError as e:
        logger.error(f"Error HTTP de Grok API: {e.response.status_code} - {e.response.text}")
        raise HTTPException(
            status_code=500,
            detail=f"Error en Grok API: {e.response.text}"
        )
    except Exception as e:
        logger.error(f"Error generando imagen: {e}")
        raise HTTPException(status_code=500, detail=f"Error generando imagen: {str(e)}")


async def generate_video(prompt: str, imagen_base_url: str, duracion: int = 6,
                         negocio_id=None, producto_id=None) -> tuple[str, float]:

    # Step 1: Create video generation request
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            "https://api.x.ai/v1/videos/generations",
            headers={
                "Authorization": f"Bearer {settings.xai_api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "grok-imagine-video",
                "prompt": prompt,
                "image_url": imagen_base_url if imagen_base_url else None,
                "n": 1,
                "aspect_ratio": "9:16", 
                "resolution": "720p" 
            }
        )
        data = response.json()
        logger.info(f"xAI video create response: {data}")
        
        if "request_id" not in data:
            raise Exception(f"Error en Grok API: {data}")
        
        request_id = data["request_id"]
        logger.info(f"Video request_id: {request_id}")
    
    # Step 2: Poll until done (max 10 minutes)
    for attempt in range(60):
        await asyncio.sleep(10)
        
        async with httpx.AsyncClient(timeout=30) as client:
            poll = await client.get(
                f"https://api.x.ai/v1/videos/{request_id}",
                headers={"Authorization": f"Bearer {settings.xai_api_key}"}
            )
            poll_data = poll.json()
            logger.info(f"Poll attempt {attempt+1}: {poll_data}")
            
            # Check if done - adjust based on actual response structure
            status = poll_data.get("status", "")
            if status == "done":
                video_url = poll_data.get("video", {}).get("url")
                break
            elif status in ["failed", "error"]:
                raise Exception(f"Video generation failed: {poll_data}")
    else:
        raise Exception("Video generation timed out after 10 minutes")
    
    logger.info(f"Video URL from xAI: {video_url}")
    
    # Step 3: Download video
    async with httpx.AsyncClient(timeout=120) as client:
        video_response = await client.get(video_url)
        video_bytes = video_response.content
    
    # Step 4: Upload to Cloudinary
    cloudinary_url = subir_video(
        video_bytes,
        f"video_{int(time.time())}",
        negocio_id=negocio_id,
        producto_id=producto_id,
    )
    logger.info(f"Video subido a Cloudinary: {cloudinary_url}")
    
    costo_usd = 0.10
    return cloudinary_url, costo_usd
