import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from jose import JWTError
from sqlalchemy import text

from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models import catalogo, negocio, canales, publicaciones, sistema, agente, mensajes  # noqa: F401 — registra modelos en metadata
from app.models.marketplace import marketplace as _mkpl_mod  # noqa: F401 — registra modelos Marketplace
from app.routers import auth_router, canales_router, categorias_router, dashboard_router, meta_config_router, productos_router, fotos_router, publicaciones_router, conversaciones_router, perfil_router, webhook_meta_router, webhook_whatsapp_router, contenido_automatico_router, piloto_automatico_router, marketplace_router, agente_router
from app.services.automatizacion.scheduler import scheduler
from app.services.sistema.notificaciones import conexiones_activas

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.getLogger("productos").setLevel(logging.INFO)

Base.metadata.create_all(bind=engine)


def _migrate_db():
    """Add new columns / enum values to existing tables without losing data."""
    import re
    _log = logging.getLogger("main")

    _SAFE_ID = re.compile(r'^[a-z_][a-z0-9_]*$')

    def _safe(identifier: str) -> str:
        """Valida que el identificador sea alfanumérico/underscore y lo devuelve entre comillas dobles."""
        if not _SAFE_ID.match(identifier):
            raise ValueError(f"Identificador SQL no válido: {identifier!r}")
        return f'"{identifier}"'

    # ── 1. Enum values (must run outside a transaction in PostgreSQL) ──
    # ALTER TYPE ... ADD VALUE no soporta parámetros vinculados en PostgreSQL;
    # los valores están hardcodeados aquí (no vienen de input externo).
    _enum_additions = [
        ("estadopublicacion",  {"programada", "lista"}),
        ("formatocontenido",   {"reel"}),
    ]
    with engine.connect() as conn:
        conn = conn.execution_options(isolation_level="AUTOCOMMIT")
        for enum_type, values in _enum_additions:
            for val in values:
                if not _SAFE_ID.match(val):
                    _log.error("Valor enum no válido ignorado: %r", val)
                    continue
                try:
                    conn.execute(text(
                        f"ALTER TYPE {enum_type} ADD VALUE IF NOT EXISTS '{val}'"
                    ))
                except Exception as e:
                    _log.warning("Enum migration (%s.%s): %s", enum_type, val, e)

    # ── 2. New columns ──
    new_columns = [
        ("publicaciones", "imagen_url",              "VARCHAR(500)"),
        ("publicaciones", "piloto_id",               "INTEGER REFERENCES piloto_automatico(id)"),
        ("publicaciones", "piloto_slot_key",          "VARCHAR(200)"),
        ("publicaciones", "auto_publicar",            "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("publicaciones", "publicar_en",              "TIMESTAMP WITH TIME ZONE"),
        ("publicaciones", "contenido_automatico_id",  "INTEGER REFERENCES contenido_automatico(id)"),
        ("publicaciones", "media_attachments",         "JSONB"),
        ("publicaciones", "video_url",                 "VARCHAR(500)"),
        ("publicaciones", "costo_usd",                 "NUMERIC(10, 6)"),
        ("agente_config",  "fb_pin_cifrado",             "TEXT"),
    ]

    with engine.connect() as conn:
        for table, col, col_type in new_columns:
            try:
                # Validar identificadores antes de interpolar
                safe_table = _safe(table)
                safe_col   = _safe(col)
                conn.execute(text(
                    f"ALTER TABLE {safe_table} ADD COLUMN IF NOT EXISTS {safe_col} {col_type}"
                ))
            except ValueError as ve:
                _log.error("Column migration abortada — %s", ve)
            except Exception as e:
                _log.warning("Column migration (%s.%s): %s", table, col, e)
        # Make texto_generado nullable (safe for existing rows)
        try:
            conn.execute(text(
                'ALTER TABLE "publicaciones" ALTER COLUMN "texto_generado" DROP NOT NULL'
            ))
        except Exception:
            pass  # already nullable
        conn.commit()

    _log.info("DB migrations completed.")


def _crear_superadmin():
    import secrets
    import string
    from app.models.auth.usuario import Usuario, RolUsuario
    from app.services.auth.auth_service import hash_password

    _log = logging.getLogger("main")
    db = SessionLocal()
    try:
        if db.query(Usuario).filter(Usuario.email == "admin@techsell.com").first():
            return

        # Usa la contraseña del .env si está configurada; si no, genera una segura
        password = settings.superadmin_password
        auto_generada = False
        if not password:
            alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
            password = "".join(secrets.choice(alphabet) for _ in range(20))
            auto_generada = True

        admin = Usuario(
            nombre="Super Admin",
            email="admin@techsell.com",
            password_hash=hash_password(password),
            rol=RolUsuario.superadmin,
        )
        db.add(admin)
        db.commit()

        if auto_generada:
            # Imprime la contraseña UNA sola vez — el operador debe guardarla
            _log.warning(
                "═══════════════════════════════════════════════════════\n"
                "  SUPERADMIN CREADO — CONTRASEÑA GENERADA AUTOMÁTICAMENTE\n"
                "  Email   : admin@techsell.com\n"
                "  Password: %s\n"
                "  Guárdala ahora. No se volverá a mostrar.\n"
                "  Para fijarla permanentemente agrega SUPERADMIN_PASSWORD=... a .env\n"
                "═══════════════════════════════════════════════════════",
                password,
            )
        else:
            _log.info("Superadmin creado: admin@techsell.com")
    finally:
        db.close()


from app.models.publicaciones.piloto_automatico import PilotoAutomatico
from app.services.automatizacion.piloto_service import schedule_piloto_jobs
from datetime import datetime

def restore_piloto_jobs():
    db = SessionLocal()
    try:
        pilotos = db.query(PilotoAutomatico).filter(
            PilotoAutomatico.activo == True,
            PilotoAutomatico.fecha_fin > datetime.now()
        ).all()
        for piloto in pilotos:
            try:
                schedule_piloto_jobs(piloto, scheduler)
                logging.getLogger("main").info(f"Restored jobs for piloto {piloto.id}")
            except Exception as e:
                logging.getLogger("main").error(f"Error restoring piloto {piloto.id}: {e}")
    finally:
        db.close()

def _seed_marketplace_categorias():
    from app.models.marketplace.marketplace import MarketplaceCategoria, MarketplaceCampo
    _log = logging.getLogger("main")
    db = SessionLocal()
    try:
        cat = db.query(MarketplaceCategoria).filter_by(nombre="Teléfonos móviles").first()
        if not cat:
            cat = MarketplaceCategoria(nombre="Teléfonos móviles")
            db.add(cat)
            db.flush()
            db.add(MarketplaceCampo(
                categoria_id=cat.id,
                nombre="Modelo",
                tipo="select",
                opciones=[
                    "Google Pixel 2", "Google Pixel 2 XL", "Google Pixel 3",
                    "Google Pixel 3 XL", "Google Pixel 3a", "Google Pixel 3a XL",
                    "Google Pixel 4", "Google Pixel 4 XL", "Samsung Galaxy S10",
                    "Samsung Galaxy S20", "Samsung Galaxy S6", "Samsung Galaxy S6 Edge",
                    "Samsung Galaxy S7", "Samsung Galaxy S7 Edge", "Samsung Galaxy S8",
                    "Samsung Galaxy S8+", "Samsung Galaxy S9", "iPhone 11",
                    "iPhone 5/5S/SE", "iPhone 5C", "iPhone 6/6S", "iPhone 6/6S Plus",
                    "iPhone 7", "iPhone 7 Plus", "iPhone 8", "iPhone 8 Plus",
                    "iPhone X", "iPhone XR", "iPhone XS",
                ],
                requerido=True,
            ))
            db.commit()
            _log.info("Seed: categoría 'Teléfonos móviles' creada con modelos.")
    except Exception as e:
        _log.warning("Seed marketplace: %s", e)
        db.rollback()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    _migrate_db()
    _crear_superadmin()
    _seed_marketplace_categorias()
    scheduler.start()
    restore_piloto_jobs()
    from app.routers.agente.agente import restaurar_jobs_agente
    restaurar_jobs_agente()
    logging.getLogger("main").info("Scheduler iniciado — revisará publicaciones antiguas cada 24 horas.")
    yield
    scheduler.shutdown()
    logging.getLogger("main").info("Scheduler detenido.")


app = FastAPI(
    title="TechSell API",
    description="Sistema de automatización de ventas de tecnología",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next) -> Response:
    """Agrega headers de seguridad HTTP a todas las respuestas."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    # HSTS solo cuando el backend se sirve por HTTPS (en desarrollo se ignora)
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # CSP básica — permite self + CDNs usados (Cloudinary, Meta)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' https://res.cloudinary.com data:; "
        "connect-src 'self' https://graph.facebook.com; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline';"
    )
    return response

app.include_router(auth_router)
app.include_router(canales_router)
app.include_router(meta_config_router)
app.include_router(categorias_router)
app.include_router(dashboard_router)
app.include_router(productos_router)
app.include_router(fotos_router)
app.include_router(publicaciones_router)
app.include_router(conversaciones_router)
app.include_router(perfil_router)
app.include_router(webhook_meta_router)
app.include_router(webhook_whatsapp_router)
app.include_router(contenido_automatico_router)
app.include_router(piloto_automatico_router)
app.include_router(marketplace_router)
app.include_router(agente_router)


@app.get("/")
def root():
    return {"mensaje": "TechSell API funcionando 🚀"}


@app.websocket("/ws/{negocio_id}")
async def websocket_negocio(
    websocket: WebSocket,
    negocio_id: int,
    token: str = Query(default=None),
):
    ws_logger = logging.getLogger("ws")

    # ── Autenticación JWT ──────────────────────────────────────────────
    if not token:
        await websocket.close(code=4001, reason="Token requerido")
        ws_logger.warning("WS rechazado — negocio_id=%d sin token", negocio_id)
        return

    try:
        from app.services.auth.auth_service import decode_access_token
        from app.database import SessionLocal
        from app.models.auth.usuario import Usuario, RolUsuario

        payload = decode_access_token(token)
        usuario_id = payload.get("sub")
        if usuario_id is None:
            raise JWTError("sub ausente")

        db = SessionLocal()
        try:
            usuario = db.query(Usuario).filter(Usuario.id == int(usuario_id)).first()
            if not usuario or not usuario.activo:
                raise JWTError("Usuario inactivo o no encontrado")
            # Solo el propio negocio puede conectarse a su canal WS
            if usuario.rol != RolUsuario.superadmin and usuario.id != negocio_id:
                await websocket.close(code=4003, reason="No autorizado para este canal")
                ws_logger.warning(
                    "WS rechazado — usuario %d intentó conectarse al canal de negocio %d",
                    usuario.id, negocio_id,
                )
                return
        finally:
            db.close()
    except JWTError as exc:
        await websocket.close(code=4001, reason="Token inválido")
        ws_logger.warning("WS rechazado — token inválido: %s", exc)
        return

    # ── Conexión autenticada ───────────────────────────────────────────
    await websocket.accept()
    conexiones_activas[negocio_id] = websocket
    ws_logger.info("Negocio %d conectado por WebSocket (usuario %s)", negocio_id, usuario_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        conexiones_activas.pop(negocio_id, None)
        ws_logger.info("Negocio %d desconectado del WebSocket", negocio_id)
