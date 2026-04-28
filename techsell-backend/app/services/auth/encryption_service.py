import base64
import hashlib
import logging
from cryptography.fernet import Fernet
from app.config import settings

_log = logging.getLogger("encryption")
_fernet_instance: Fernet | None = None


def _get_fernet() -> Fernet:
    """
    Devuelve la instancia Fernet usando ENCRYPTION_KEY del .env.
    Si no está configurada, deriva una clave a partir de SECRET_KEY con un salt
    dedicado (separado del firmado JWT). Advertencia en producción sin clave propia.
    """
    global _fernet_instance
    if _fernet_instance is not None:
        return _fernet_instance

    if settings.encryption_key:
        # Clave configurada explícitamente — siempre preferida
        raw = settings.encryption_key.encode()
    else:
        _log.warning(
            "ENCRYPTION_KEY no configurada — derivando clave de SECRET_KEY. "
            "Define ENCRYPTION_KEY=<32-bytes-base64> en .env para mayor seguridad."
        )
        # Salt fijo distinto del JWT para que las claves sean independientes
        raw = (settings.secret_key + ":fernet-encryption-v1").encode()

    digest = hashlib.sha256(raw).digest()
    _fernet_instance = Fernet(base64.urlsafe_b64encode(digest))
    return _fernet_instance


def encrypt(plaintext: str) -> str:
    return _get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    return _get_fernet().decrypt(ciphertext.encode()).decode()
