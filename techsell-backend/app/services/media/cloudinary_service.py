import cloudinary
import cloudinary.uploader
from app.config import settings

cloudinary.config(
    cloud_name=settings.cloudinary_cloud_name,
    api_key=settings.cloudinary_api_key,
    api_secret=settings.cloudinary_api_secret
)

import io


def _build_folder(base: str, negocio_id=None, producto_id=None) -> str:
    """Builds a segmented folder path: techsell/{base}/negocios/{negocio_id}/productos/{producto_id}"""
    if negocio_id and producto_id:
        return f"techsell/negocios/{negocio_id}/productos/{producto_id}"
    if negocio_id:
        return f"techsell/negocios/{negocio_id}/{base}"
    return f"techsell/{base}"


def _extract_public_id(url: str) -> str:
    """Extract full Cloudinary public_id (including folder) from a secure_url."""
    parts = url.split('/upload/')
    if len(parts) != 2:
        return url
    path = parts[1]
    # Strip version prefix (e.g. v1234567890/)
    if path.startswith('v') and '/' in path:
        first_slash = path.index('/')
        if path[1:first_slash].isdigit():
            path = path[first_slash + 1:]
    # Strip file extension
    return path.rsplit('.', 1)[0]


def subir_foto(archivo_bytes: bytes, nombre_archivo: str,
               negocio_id=None, producto_id=None) -> str:
    """Sube una imagen a Cloudinary y retorna la URL pública."""
    folder = _build_folder("productos", negocio_id, producto_id)
    resultado = cloudinary.uploader.upload(
        archivo_bytes,
        folder=folder,
        public_id=nombre_archivo,
        overwrite=True,
        resource_type="image"
    )
    return resultado["secure_url"]


def subir_media(archivo_bytes: bytes, nombre_archivo: str, content_type: str,
                negocio_id=None, producto_id=None) -> str:
    """Sube un archivo (foto o video) a Cloudinary y retorna la URL pública."""
    resource_type = "auto"
    if content_type.startswith("image/"):
        resource_type = "image"
    elif content_type.startswith("video/"):
        resource_type = "video"

    folder = _build_folder("publicaciones", negocio_id, producto_id)
    resultado = cloudinary.uploader.upload(
        archivo_bytes,
        folder=folder,
        public_id=nombre_archivo,
        overwrite=True,
        resource_type=resource_type
    )
    return resultado["secure_url"]


def subir_video(video_bytes: bytes, nombre_archivo: str,
                negocio_id=None, producto_id=None) -> str:
    """Sube un video a Cloudinary y retorna la URL pública."""
    folder = _build_folder("videos", negocio_id, producto_id)
    resultado = cloudinary.uploader.upload(
        io.BytesIO(video_bytes),
        folder=folder,
        public_id=nombre_archivo,
        resource_type="video",
        format="mp4"
    )
    return resultado["secure_url"]


def eliminar_foto(url: str) -> None:
    """Elimina un archivo de Cloudinary por su URL."""
    public_id = _extract_public_id(url)
    cloudinary.uploader.destroy(public_id)
