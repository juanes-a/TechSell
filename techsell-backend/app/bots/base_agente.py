"""
Shared utilities for Facebook and Instagram Playwright agents.

Exported:
  _USER_AGENT       — Common browser user-agent string
  _SAME_SITE_MAP    — Cookie sameSite normalization map
  normalizar_cookies() — Unified cookie normalizer for Playwright
  EstadoBot         — Persists per-thread reply state across restarts
  apply_stealth()   — Applies playwright-stealth if available
  loop_conversacional() — Shared follow-up polling loop (FB & IG both use this)
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Callable

logger = logging.getLogger("base_agente")

# ── Constants ─────────────────────────────────────────────────────────────────

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

_SAME_SITE_MAP = {
    "strict":         "Strict",
    "lax":            "Lax",
    "none":           "None",
    "no_restriction": "None",
    "unspecified":    "Lax",
}

# ── Cookie normalization ──────────────────────────────────────────────────────

def normalizar_cookies(
    cookies: list,
    domain_filter: str | None = None,
    default_domain: str | None = None,
    default_same_site: str = "Lax",
) -> list:
    """
    Normalize a raw cookie list for use with Playwright's context.add_cookies().

    Parameters
    ----------
    cookies          Raw cookie dicts (from Cookie-Editor or similar).
    domain_filter    If given, prefer cookies whose domain contains this string;
                     falls back to the full list if none match.
    default_domain   Fallback domain when a cookie has none.
    default_same_site Default SameSite value when cookie's value is unknown.
    """
    ALLOWED = {"name", "value", "domain", "path", "expires", "httpOnly", "secure", "sameSite"}

    if domain_filter:
        filtered = [c for c in cookies if domain_filter in c.get("domain", "")]
        if filtered:
            cookies = filtered

    result = []
    for c in cookies:
        nc = {k: v for k, v in c.items() if k in ALLOWED}
        nc.setdefault("path", "/")
        if default_domain:
            nc.setdefault("domain", default_domain)
        raw_ss = str(nc.get("sameSite", "")).lower()
        nc["sameSite"] = _SAME_SITE_MAP.get(raw_ss, default_same_site)
        # Ensure domain starts with "." for cross-subdomain cookies
        domain = nc.get("domain", "")
        if domain and not domain.startswith(".") and "." in domain:
            nc["domain"] = "." + domain
        result.append(nc)
    return result


# ── Persistent thread state ───────────────────────────────────────────────────

class EstadoBot:
    """
    Persists per-thread reply state in a JSON file so the bot doesn't
    re-respond to the same message after a restart.

    JSON structure:
    {
        "hilos": {
            "THREAD_ID": {
                "ultimo_mensaje_visto": "...",
                "timestamp": 1234567890.0,
                "respondido": true
            }
        }
    }
    """

    def __init__(self, archivo: str):
        self.archivo = Path(archivo)
        self._datos: dict = self._cargar()

    def _cargar(self) -> dict:
        if self.archivo.exists():
            try:
                with open(self.archivo) as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                logger.warning("EstadoBot — estado corrupto en %s, iniciando vacío", self.archivo)
        return {"hilos": {}}

    def _guardar(self):
        try:
            with open(self.archivo, "w") as f:
                json.dump(self._datos, f, indent=2, ensure_ascii=False)
        except IOError as e:
            logger.error("EstadoBot — no se pudo guardar: %s", e)

    def ya_respondido(self, thread_id: str, ultimo_mensaje: str) -> bool:
        """True if we already replied to this exact message in this thread."""
        hilo = self._datos["hilos"].get(thread_id, {})
        return hilo.get("ultimo_mensaje_visto") == ultimo_mensaje and hilo.get("respondido", False)

    def marcar_respondido(self, thread_id: str, ultimo_mensaje: str):
        """Record that we replied to the last message of this thread."""
        self._datos["hilos"][thread_id] = {
            "ultimo_mensaje_visto": ultimo_mensaje,
            "timestamp": time.time(),
            "respondido": True,
        }
        self._guardar()

    def limpiar_viejos(self, dias: int = 30):
        """Remove threads not updated in the last `dias` days."""
        limite = time.time() - dias * 86400
        antes = len(self._datos["hilos"])
        self._datos["hilos"] = {
            tid: datos for tid, datos in self._datos["hilos"].items()
            if datos.get("timestamp", 0) > limite
        }
        if len(self._datos["hilos"]) < antes:
            logger.info("EstadoBot — eliminados %d hilos viejos", antes - len(self._datos["hilos"]))
            self._guardar()


# ── Stealth helper ────────────────────────────────────────────────────────────

def apply_stealth(page) -> None:
    """Apply playwright-stealth to a page if the library is available."""
    try:
        from playwright_stealth import Stealth as _S
        _S().apply_stealth_sync(page)
    except Exception:
        pass


# ── Shared conversational follow-up loop ─────────────────────────────────────

def loop_conversacional(
    page,
    extraer_fn: Callable,
    enviar_fn: Callable,
    generar_respuesta: Callable,
    estado: EstadoBot,
    thread_id: str,
    sender_name: str,
    mensajes_iniciales: list,
    on_enviado: Callable | None = None,
    contact_name: str = "",
    max_rondas: int = 3,
    poll_interval_ms: int = 10_000,
    poll_attempts: int = 6,
) -> int:
    """
    After sending the first reply, stay in the thread and wait for follow-up
    messages from the client.  Uses polling (not DOM observer — works for both
    FB and IG) and returns the number of additional replies sent.

    Parameters
    ----------
    page               Active Playwright page already navigated to the thread.
    extraer_fn         Platform-specific message extractor: page → list[{texto, de_mi}]
    enviar_fn          Platform-specific send function: (page, texto) → None
    generar_respuesta  AI callback: (thread_id, sender_name, mensajes) → str | None
    estado             EstadoBot instance for dedup tracking.
    thread_id          Platform thread identifier.
    sender_name        Display name of the contact.
    mensajes_iniciales List of messages already visible when the loop starts.
    on_enviado         Optional callback fired after each confirmed send.
    contact_name       Real contact name (may differ from sidebar label) — used
                       to filter FB/IG sender-name labels from extracted messages.
    max_rondas         Maximum follow-up rounds (default 3).
    poll_interval_ms   Milliseconds between each poll (default 10 s).
    poll_attempts      Poll attempts per round before giving up (default 6 → 60 s).
    """
    _cn = contact_name or sender_name
    _noise = {t.strip().lower() for t in _cn.split() if t.strip()} | {_cn.lower().strip()}

    def _filtrar(msgs: list) -> list:
        return [m for m in msgs if m["texto"].lower().strip() not in _noise]

    page.wait_for_timeout(1500)
    snapshot = _filtrar(extraer_fn(page))
    textos_vistos = {m["texto"] for m in snapshot}
    enviados = 0

    for _ in range(max_rondas):
        cliente_respondio = False

        for _ in range(poll_attempts):
            page.wait_for_timeout(poll_interval_ms)
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            except Exception:
                pass

            nuevos = _filtrar(extraer_fn(page))
            nuevos_reales = [m for m in nuevos if m["texto"] not in textos_vistos]
            if not nuevos_reales:
                continue

            # Skip if last new message is ours
            if nuevos_reales[-1].get("de_mi", False):
                textos_vistos.update(m["texto"] for m in nuevos)
                continue

            # Wait 3 s to catch rapid-fire messages before final scrape
            page.wait_for_timeout(3000)
            try:
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            except Exception:
                pass
            mensajes_iniciales = _filtrar(extraer_fn(page))
            cliente_respondio = True
            break

        if not cliente_respondio:
            break

        respuesta = generar_respuesta(thread_id, sender_name, mensajes_iniciales)
        if not respuesta:
            break

        enviar_fn(page, respuesta)
        enviados += 1

        if mensajes_iniciales:
            estado.marcar_respondido(thread_id, mensajes_iniciales[-1].get("texto", ""))

        if on_enviado:
            try:
                on_enviado(thread_id, sender_name, respuesta)
            except Exception as e:
                logger.error("loop_conversacional — on_enviado error (hilo %s): %s", thread_id, e)

        page.wait_for_timeout(1500)
        snapshot = _filtrar(extraer_fn(page))
        textos_vistos = {m["texto"] for m in snapshot}

    return enviados
