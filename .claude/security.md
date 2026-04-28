# TechSell Security Rules

FastAPI · SQLAlchemy · JWT · Pydantic · bcrypt

---

## Validación de inputs (Pydantic)

Toda entrada del usuario pasa por un schema Pydantic. Nunca recibir datos crudos en endpoints.

```python
from pydantic import BaseModel, EmailStr
from decimal import Decimal
from typing import Optional
from app.models.producto import EstadoProducto

# Schema de creación — solo campos permitidos, sin ID ni negocio_id
class ProductoCrear(BaseModel):
    nombre: str
    categoria_id: Optional[int] = None
    precio: Decimal                 # Decimal, no float (precisión monetaria)
    precio_negociable: bool = False
    precio_minimo: Optional[Decimal] = None
    descripcion_tecnica: Optional[str] = None

# Schema de actualización — todos opcionales (PATCH semántico)
class ProductoActualizar(BaseModel):
    nombre: Optional[str] = None
    precio: Optional[Decimal] = None
    estado: Optional[EstadoProducto] = None  # Enum, no string libre

# Schema de respuesta — nunca exponer password_hash ni tokens crudos
class ProductoRespuesta(ProductoBase):
    id: int
    negocio_id: Optional[int] = None
    estado: EstadoProducto
    fotos: list[FotoProductoInfo] = []
    model_config = {"from_attributes": True}  # Para ORM
```

**Reglas:**
- Usar `EmailStr` para emails (valida formato automáticamente)
- Usar `Decimal` para precios, nunca `float`
- Usar Enums de SQLAlchemy (`EstadoProducto`, `RolUsuario`) en schemas
- Schemas de respuesta nunca incluyen `password_hash`, API keys, ni tokens completos
- `model_config = {"from_attributes": True}` en todo schema de respuesta ORM

---

## JWT — creación y validación

```python
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict) -> str:
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload["exp"] = expire
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)

def decode_access_token(token: str) -> dict:
    """Retorna el payload o lanza JWTError si es inválido."""
    return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
```

**Reglas:**
- Algoritmo: `HS256`, expiración: 24h (`jwt_expire_minutes = 1440`)
- `secret_key` solo desde `settings` (env var), nunca hardcodeado
- `datetime.now(timezone.utc)` — siempre timezone-aware
- El payload incluye `sub` (user ID como string) y `rol`
- `JWTError` propagado como 401 en la dependency

---

## RBAC — dependency injection

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.usuario import Usuario, RolUsuario
from app.services.auth_service import decode_access_token

bearer = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(credentials.credentials)
        usuario_id = payload.get("sub")
        if usuario_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    usuario = db.query(Usuario).filter(Usuario.id == int(usuario_id)).first()
    if not usuario or not usuario.activo:
        raise credentials_exception
    return usuario


def require_superadmin(current_user: Usuario = Depends(get_current_user)) -> Usuario:
    if current_user.rol != RolUsuario.superadmin:
        raise HTTPException(status_code=403, detail="Se requiere rol superadmin")
    return current_user
```

**Uso en endpoints:**
```python
@router.get("/", response_model=List[ProductoRespuesta])
def listar(db=Depends(get_db), current_user=Depends(get_current_user)):
    q = db.query(Producto)
    # Negocio solo ve sus propios productos
    if current_user.rol != RolUsuario.superadmin:
        q = q.filter(Producto.negocio_id == current_user.id)
    return q.all()

@router.post("/register", status_code=201)
def registrar(_: Usuario = Depends(require_superadmin), ...):
    # Solo superadmin puede crear negocios
```

**Reglas:**
- Todo endpoint protegido usa `Depends(get_current_user)`
- Solo superadmin usa `Depends(require_superadmin)`
- Filtrar siempre por `negocio_id == current_user.id` para rol `negocio`
- Verificar `usuario.activo` en la dependency (no solo existencia)
- Errores de auth: siempre 401 con `WWW-Authenticate: Bearer`

---

## Prevención de SQL Injection

SQLAlchemy ORM exclusivamente. Nunca concatenar SQL con input del usuario.

```python
# CORRECTO — ORM parameterizado
usuario = db.query(Usuario).filter(Usuario.email == datos.email).first()
productos = db.query(Producto).filter(
    Producto.negocio_id == current_user.id,
    Producto.estado == EstadoProducto.disponible
).all()

# CORRECTO — text() con parámetros para migraciones (solo schema names seguros)
conn.execute(text("ALTER TABLE productos ADD COLUMN IF NOT EXISTS nueva_col TEXT"))

# INCORRECTO — nunca hacer esto
db.execute(f"SELECT * FROM usuarios WHERE email = '{email}'")
```

---

## Enmascaramiento de tokens

Los tokens de Meta/Evolution se guardan completos en BD pero se enmascaran en respuestas.

```python
# En el schema de respuesta de MetaConfig
class MetaConfigRespuesta(BaseModel):
    page_access_token: Optional[str] = None  # Enmascarado
    ig_access_token: Optional[str] = None    # Enmascarado

    @staticmethod
    def _mask(token: str | None) -> str | None:
        if not token or len(token) < 10:
            return token
        return token[:6] + "..." + token[-4:]
```

**Endpoint especial `/revelar` requiere autenticación adicional y solo retorna tokens al dueño.**

**Logging — nunca loguear tokens completos:**
```python
logger.debug("Token recibido (primeros 40 chars): %r", raw[:40])
logger.debug("Longitud del token: %d", len(raw))
# NUNCA: logger.debug("Token: %s", token)
```

---

## Variables de entorno

Toda credencial y configuración sensible en `.env`, nunca en código:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str          # Obligatoria — falla si falta
    secret_key: str            # Obligatoria — falla si falta
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cloudinary_api_key: str
    cloudinary_api_secret: str
    groq_api_key: str = ""
    openai_api_key: str = ""
    xai_api_key: str = ""

    meta_page_access_token: str = ""
    meta_webhook_verify_token: str = "techsell_webhook_2026"
    evolution_api_key: str = ""
    owner_whatsapp_number: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignora vars desconocidas sin error

settings = Settings()
```

**Reglas:**
- Campos sin default son obligatorios (la app falla al inicio si faltan)
- Campos opcionales tienen default vacío `""` para servicios externos
- `.env` está en `.gitignore`
- Acceso siempre via `from app.config import settings`

---

## CORS

Solo el frontend local está permitido:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

En producción: reemplazar `allow_origins` con el dominio HTTPS real.

---

## Autenticación WebSocket

El token JWT se pasa como query param (limitación del protocolo WebSocket):

```python
# Backend — extrae token del query param
@app.websocket("/ws/{negocio_id}")
async def websocket_negocio(websocket: WebSocket, negocio_id: int, token: str = ""):
    await websocket.accept()
    # Validar token aquí si se requiere autenticación estricta
```

```javascript
// Frontend — incluir token en la URL
ws = new WebSocket(`ws://127.0.0.1:8000/ws/${negocioId}?token=${token}`)
```

---

## Checklist de seguridad por endpoint nuevo

- [ ] Schema Pydantic para el body (no `dict` crudo)
- [ ] `Depends(get_current_user)` en el endpoint
- [ ] Filtro por `negocio_id == current_user.id` si aplica
- [ ] `require_superadmin` si es operación de plataforma
- [ ] Respuesta usa schema de salida (no el modelo ORM directo)
- [ ] Tokens/secrets enmascarados en respuestas
- [ ] Sin concatenación de strings en queries SQL
