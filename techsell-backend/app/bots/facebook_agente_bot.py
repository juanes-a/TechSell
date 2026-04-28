"""
facebook_agente_loop.py — Modo 24/7 para FacebookAgenteBot

Mejoras sobre facebook_agente_bot.py:
  1. Browser persistente: se lanza una sola vez, nunca se cierra entre ciclos.
  2. MutationObserver: detecta cambios en el DOM del inbox de forma pasiva
     (0 % CPU mientras no llega nada), en lugar de abrir/cerrar el browser.
  3. Estado persistente: guarda en JSON qué hilos ya respondiste y cuál fue
     el último mensaje visto, para no reprocesar conversaciones viejas.
  4. Detección de no-leídos: escanea solo los hilos que tienen el badge azul
     de "no leído", en lugar de visitar todos.
  5. Recuperación automática: si hay un crash o las cookies expiran, espera
     y reintenta sin matar el proceso.

Uso mínimo:
    from facebook_agente_bot import FacebookAgenteBot
    from facebook_agente_loop import AgenteLoop

    def mi_cerebro(thread_id, nombre, mensajes):
        # Tu lógica de IA aquí
        return "Hola, ¿en qué te puedo ayudar?"

    loop = AgenteLoop(
        bot=FacebookAgenteBot("cookies.json", headless=True),
        generar_respuesta=mi_cerebro,
        estado_archivo="estado_bot.json",   # Donde guarda el estado
        intervalo_idle=90,                  # Segundos entre scans cuando no hay cambios
        timeout_observer=60,                # Segundos esperando el observer antes de hacer scan manual
    )
    loop.run()
"""
from __future__ import annotations

import json
import logging
import time
import random
from typing import Callable

from app.bots.base_agente import (
    _USER_AGENT,
    _SAME_SITE_MAP,
    EstadoBot,
    normalizar_cookies,
    apply_stealth,
    loop_conversacional,
)

logger = logging.getLogger("fb_loop")


# ─────────────────────────────────────────────────────────────────────────────
# JS: MutationObserver que registra cambios en el sidebar del inbox
# Se instala una sola vez y permanece activo mientras el browser esté abierto.
# ─────────────────────────────────────────────────────────────────────────────
_JS_INSTALAR_OBSERVER = """
() => {
    if (window.__fbBotObserverActivo) return 'ya_activo';

    window.__fbBotCambioDetectado = false;

    // El sidebar de Messenger contiene los items de conversación.
    // Observamos todo el body en modo subtree para no perder nada,
    // pero el callback es tan liviano que no impacta el rendimiento.
    const obs = new MutationObserver(() => {
        window.__fbBotCambioDetectado = true;
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
    window.__fbBotObserver = obs;
    window.__fbBotObserverActivo = true;
    return 'instalado';
}
"""

# JS: resetear la bandera después de leerla
_JS_RESET_BANDERA = "() => { window.__fbBotCambioDetectado = false; }"

# JS: leer y resetear en una sola operación atómica
_JS_LEER_Y_RESET = """
() => {
    const val = window.__fbBotCambioDetectado || false;
    window.__fbBotCambioDetectado = false;
    return val;
}
"""

# JS: detectar hilos con badge de "no leído" (punto azul o texto en negrita)
# Messenger marca conversaciones no leídas con:
#   - Un span con font-weight 700/bold en el nombre
#   - A veces un pequeño círculo azul (div con background azul)
# Retorna lista de {href, label, tiene_no_leido}
_JS_DETECTAR_NO_LEIDOS = r"""
() => {
    const links = Array.from(document.querySelectorAll('a[href]'))
        .filter(a => a.href.includes('/messages/t/') || a.href.includes('/messages/e2ee/t/'));

    return links.map(a => {
        // Texto del preview
        const label = (a.innerText || a.textContent || '').trim();

        // Indicador 1: nombre del remitente en negrita (font-weight >= 600 para no-leído)
        // Facebook usa fw=600 para hilos no leídos, fw=400/500 para leídos.
        const boldSpans = Array.from(a.querySelectorAll('span, div')).filter(el => {
            const fw = window.getComputedStyle(el).fontWeight;
            return parseInt(fw, 10) >= 600;
        });

        // Indicador 2: badge numérico (ej: "3 mensajes sin leer")
        const badgeTexts = Array.from(a.querySelectorAll('[aria-label]'))
            .map(el => el.getAttribute('aria-label') || '')
            .filter(t => /sin leer|unread/i.test(t));

        // Indicador 3: punto azul (div pequeño con background azul/índigo)
        const puntosAzules = Array.from(a.querySelectorAll('div, span')).filter(el => {
            const bg = window.getComputedStyle(el).backgroundColor;
            const sz = parseFloat(window.getComputedStyle(el).width);
            // RGB de azul Messenger ~ (0, 153, 255) o similares
            return sz <= 14 && sz >= 6 && /rgb\(0,\s*\d+,\s*25[0-5]\)|rgb\(24,\s*119,\s*242\)/i.test(bg);
        });

        const tieneNoLeido = boldSpans.length > 0 || badgeTexts.length > 0 || puntosAzules.length > 0;

        return { href: a.href, label, tieneNoLeido };
    });
}
"""


def _limpiar_label(label: str, thread_id: str) -> str:
    """Extract sender name from a Facebook thread sidebar label."""
    if not label:
        return thread_id
    # Sidebar labels are multiline: first line is the name, rest is message preview + timestamp.
    name = label.split("\n")[0].strip()
    # Also split on · (name · timestamp format)
    name = name.split("·")[0].strip()
    for prefix in ("Tú: ", "tú: ", "You: ", "you: ", "Enviaste: ", "enviaste: "):
        if name.startswith(prefix):
            name = name[len(prefix):]
    return name or thread_id


# ─────────────────────────────────────────────────────────────────────────────
# Helpers de navegación mejorada
# ─────────────────────────────────────────────────────────────────────────────

import re as _re

_THREAD_RE = _re.compile(r"/messages/(?:e2ee/)?t/([^/?#]+)")
_BASE       = "https://www.facebook.com"
_INBOX      = f"{_BASE}/messages/"

_YO_PREFIXES = ("tú:", "tú enviaste", "enviaste:", "you:", "you sent")

def _nosotros_respondimos_ultimo(label: str) -> bool:
    low = label.lower()
    return any(p in low for p in _YO_PREFIXES)


def _navegar_inbox_si_necesario(page) -> bool:
    """
    Vuelve al inbox solo si no estamos ya en la URL de mensajes.
    Evita un page.goto innecesario si ya estamos en la página correcta.
    """
    url = page.url
    if "/messages/" in url:
        # Ya estamos en alguna parte de Messages, volver al inbox sin reload
        try:
            page.goto(_INBOX, timeout=15000)
            page.wait_for_timeout(1500)
            return False  # No fue necesario reload completo
        except Exception as e:
            logger.warning("Error navegando a inbox: %s", e)
    else:
        page.goto(_INBOX, timeout=20000)
        page.wait_for_timeout(2000)
    return True


def _scroll_sidebar(page):
    """Scroll en el sidebar para cargar conversaciones paginadas."""
    page.evaluate("""() => {
        const listas = document.querySelectorAll(
            '[role="navigation"] [role="list"], [role="list"], [role="listbox"]'
        );
        for (const el of listas) {
            if (el.scrollHeight > el.clientHeight) el.scrollTop += 600;
        }
    }""")
    page.wait_for_timeout(800)


# ─────────────────────────────────────────────────────────────────────────────
# AgenteLoop: clase principal
# ─────────────────────────────────────────────────────────────────────────────

class FacebookAgenteBot:
    """
    Low-level Facebook Messenger bot: cookies, browser helpers, one-shot sync.
    AgenteLoop uses an instance of this as its `bot` parameter.
    """
    MAX_CONVERSACIONES = 30

    def __init__(
        self,
        cookies_file: str,
        headless: bool = False,
        pin: str | None = None,
        solicitar_input=None,
    ):
        self.cookies_file = cookies_file
        self.headless = headless
        self.pin = pin
        self.solicitar_input = solicitar_input

    def _load_cookies(self, context):
        with open(self.cookies_file) as f:
            cookies = json.load(f)
        context.add_cookies(
            normalizar_cookies(cookies, domain_filter="facebook.com", default_domain=".facebook.com")
        )

    def _cerrar_modal_pin(self, page) -> bool:
        """Handle FB Messenger E2EE PIN prompt. Returns True if modal was found."""

        # Strategy 1: 6-digit restoration modal ("Introduce tu PIN para restaurar los chats")
        # Facebook shows this with individual single-digit input boxes, not a text field.
        try:
            heading = page.locator('text="Introduce tu PIN para restaurar los chats"')
            heading.wait_for(timeout=3000, state="visible")

            pin = self.pin
            if not pin and self.solicitar_input:
                screenshot_path = "/tmp/fb_pin_modal.png"
                try:
                    page.screenshot(path=screenshot_path)
                except Exception:
                    screenshot_path = None
                pin = self.solicitar_input(
                    "pin_facebook",
                    "Se requiere PIN de 6 dígitos para acceder a los chats cifrados de Facebook.",
                    screenshot_path,
                )

            if pin:
                # Click the first digit box and type each digit — they auto-advance
                first_input = page.locator("input").first
                first_input.click()
                page.wait_for_timeout(200)
                for digit in str(pin):
                    page.keyboard.press(digit)
                    page.wait_for_timeout(120)
                page.wait_for_timeout(1500)
                logger.info("PIN E2EE ingresado (modal de restauración)")
            else:
                # No PIN available — dismiss modal so the rest of the inbox still works
                for close_sel in ('[aria-label="Cerrar"]', '[aria-label="Close"]', 'div[aria-label="Cerrar"]'):
                    try:
                        page.locator(close_sel).first.click(timeout=1000)
                        break
                    except Exception:
                        pass
                logger.warning("PIN E2EE no configurado — chats E2EE no accesibles")
            return True
        except Exception:
            pass

        # Strategy 2: classic text input with PIN in placeholder/aria-label
        for sel in ('input[placeholder*="PIN"]', 'input[aria-label*="PIN"]', 'input[placeholder*="pin"]'):
            try:
                inp = page.locator(sel).first
                inp.wait_for(timeout=2000, state="visible")
                pin = self.pin
                if not pin and self.solicitar_input:
                    screenshot_path = "/tmp/fb_pin_classic.png"
                    try:
                        page.screenshot(path=screenshot_path)
                    except Exception:
                        screenshot_path = None
                    pin = self.solicitar_input(
                        "pin_facebook",
                        "Se requiere PIN de Facebook E2EE.",
                        screenshot_path,
                    )
                if pin:
                    inp.fill(pin)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(1500)
                return True
            except Exception:
                continue
        return False

    def _human_noise(self, page):
        time.sleep(random.uniform(0.4, 1.2))

    def _extraer_mensajes(self, page) -> list[dict]:
        try:
            return page.evaluate(r"""() => {
                // Scope to the main chat panel — avoids picking up sidebar [role="row"] items.
                const chatArea = document.querySelector('[role="main"]') || document.body;
                const msgs = [];

                // Metadata prefixes that appear in H5/H4 or receipt SPANs — never message content.
                const META = ['Has enviado', 'You sent', 'Escribir,', 'Write,'];

                for (const row of chatArea.querySelectorAll('[role="row"]')) {
                    // Skip date/time separator rows (data-scope includes "date_break")
                    const scopes = Array.from(row.querySelectorAll('[data-scope]'))
                        .map(el => el.getAttribute('data-scope'));
                    if (scopes.includes('date_break')) continue;

                    // de_mi: Facebook identifies sent messages with "Has enviado" / "You sent"
                    // at the start of the row's full innerText (either in an H5 or plain text).
                    // The old [data-scope="sent_message"] selector no longer exists in the DOM.
                    const rawText = (row.innerText || '').trim();
                    const de_mi = /^(Has enviado|You sent)\b/i.test(rawText);

                    // Extract the actual message body:
                    // Skip H4 (timestamp) and H5 (sender-name / "Has enviado") elements,
                    // AND any [dir="auto"] nested inside those headings — FB renders the
                    // sender name as H5 > SPAN[dir="auto"], so both must be excluded.
                    let texto = '';
                    for (const el of row.querySelectorAll('[dir="auto"]')) {
                        const tag = el.tagName;
                        if (tag === 'H4' || tag === 'H5') continue;
                        if (el.closest('H4, H5')) continue;  // skip children of name/timestamp headings
                        const t = (el.innerText || el.textContent || '').trim();
                        if (!t) continue;
                        if (META.some(m => t.startsWith(m))) continue;
                        texto = t;
                        break;
                    }

                    if (!texto) continue;
                    msgs.push({ texto, de_mi });
                }
                return msgs;
            }""")
        except Exception as e:
            logger.warning("Error extrayendo mensajes: %s", e)
            return []

    def _enviar(self, page, texto: str):
        inbox = page.locator('[role="textbox"]').first
        inbox.wait_for(timeout=5000, state="visible")
        inbox.click()
        page.wait_for_timeout(300)
        inbox.fill(texto)
        page.wait_for_timeout(400)
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)

    def sincronizar(
        self,
        generar_respuesta: Callable,
        on_enviado: Callable | None = None,
    ) -> int:
        """One-shot inbox scan. Returns number of replies sent."""
        import os, tempfile
        from playwright.sync_api import sync_playwright

        enviados = [0]
        orig_on_enviado = on_enviado

        def _counted(tid, name, text):
            enviados[0] += 1
            if orig_on_enviado:
                orig_on_enviado(tid, name, text)

        estado_tmp = tempfile.mktemp(suffix=".json")
        loop = AgenteLoop(
            bot=self,
            generar_respuesta=generar_respuesta,
            on_enviado=_counted,
            estado_archivo=estado_tmp,
        )
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=self.headless,
                    args=["--no-sandbox", "--disable-dev-shm-usage"],
                )
                context = browser.new_context(
                    user_agent=_USER_AGENT,
                    viewport={"width": 1280, "height": 800},
                )
                self._load_cookies(context)
                page = context.new_page()
                apply_stealth(page)
                try:
                    loop._inicializar_pagina(page)
                    loop._scan_y_responder(page, solo_no_leidos=False)
                finally:
                    try:
                        browser.close()
                    except Exception:
                        pass
        finally:
            try:
                os.unlink(estado_tmp)
            except Exception:
                pass
        return enviados[0]


class AgenteLoop:
    """
    Mantiene el browser abierto y corre en bucle infinito, respondiendo
    mensajes nuevos lo antes posible sin desperdiciar recursos.

    Parámetros
    ----------
    bot : FacebookAgenteBot
        Instancia del bot original (cookies, headless, pin, etc.).
    generar_respuesta : Callable[[str, str, list], str | None]
        Tu función de IA. Recibe (thread_id, nombre_remitente, lista_mensajes).
    on_enviado : Callable[[str, str, str], None] | None
        Callback opcional: (thread_id, nombre, texto_enviado).
    estado_archivo : str
        Ruta al JSON donde se guarda el estado entre reinicios.
    intervalo_idle : int
        Segundos entre scans cuando no se detectan cambios en el observer.
        Default: 90s.  Bajar = más reactivo, más carga en FB.
    timeout_observer : int
        Segundos que espera el observer antes de hacer un scan manual de todos
        modos (por si el observer perdió algún cambio).  Default: 60s.
    max_reintentos : int
        Cuántas veces reintenta ante un crash antes de rendirse.  Default: 10.
    """

    def __init__(
        self,
        bot,
        generar_respuesta: Callable,
        on_enviado: Callable | None = None,
        estado_archivo: str = "estado_bot.json",
        intervalo_idle: int = 90,
        timeout_observer: int = 60,
        max_reintentos: int = 10,
    ):
        self.bot               = bot
        self.generar_respuesta = generar_respuesta
        self.on_enviado        = on_enviado
        self.estado            = EstadoBot(estado_archivo)
        self.intervalo_idle    = intervalo_idle
        self.timeout_observer  = timeout_observer
        self.max_reintentos    = max_reintentos

    # ── Punto de entrada público ──────────────────────────────────────────────

    def run(self):
        """
        Arranca el loop 24/7. Bloquea el hilo actual.
        Llama a esto desde un hilo/proceso dedicado.
        """
        intentos = 0
        while intentos < self.max_reintentos:
            try:
                logger.info("AgenteLoop — iniciando sesión (intento %d)", intentos + 1)
                self._run_sesion()
                # Si _run_sesion termina sin excepción es porque alguien llamó
                # a stop(), lo cual no está implementado aquí pero podría serlo.
                break
            except KeyboardInterrupt:
                logger.info("AgenteLoop — detenido por el usuario")
                break
            except Exception as e:
                intentos += 1
                espera = min(30 * intentos, 300)  # backoff: 30s, 60s, …, 300s
                logger.error(
                    "AgenteLoop — error en sesión: %s. Reintentando en %ds (intento %d/%d)",
                    e, espera, intentos, self.max_reintentos,
                )
                time.sleep(espera)

        logger.info("AgenteLoop — terminado")

    # ── Sesión completa (browser abierto hasta error o stop) ─────────────────

    def _run_sesion(self):
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=self.bot.headless,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
            )
            self.bot._load_cookies(context)
            page = context.new_page()

            # Stealth
            try:
                from playwright_stealth import Stealth as _S
                _S().apply_stealth_sync(page)
            except Exception:
                pass

            try:
                self._inicializar_pagina(page)
                self._loop_principal(page)
            finally:
                try:
                    browser.close()
                except Exception:
                    pass

    # ── Inicialización de la página ───────────────────────────────────────────

    def _inicializar_pagina(self, page):
        from playwright.sync_api import TimeoutError as PWTimeout

        page.goto(_INBOX, timeout=30000)
        page.wait_for_timeout(2000)

        if "login" in page.url.lower():
            raise ValueError(
                "Cookies de Facebook inválidas o expiradas. "
                "Actualiza las cookies en Configuración → Marketplace."
            )

        # Manejar PIN E2EE si aparece
        if self.bot._cerrar_modal_pin(page):
            page.wait_for_timeout(2000)

        # Esperar que aparezcan conversaciones
        try:
            page.wait_for_selector(
                'a[href*="/messages/t/"], a[href*="/messages/e2ee/t/"]',
                timeout=25000,
                state="attached",
            )
        except PWTimeout:
            page.screenshot(path="/tmp/fb_loop_init_debug.png")
            raise ValueError("No se cargó el inbox. Screenshot: /tmp/fb_loop_init_debug.png")

        # Instalar el MutationObserver
        resultado = page.evaluate(_JS_INSTALAR_OBSERVER)
        logger.info("AgenteLoop — MutationObserver: %s", resultado)

        # Limpiar estado viejo al iniciar
        self.estado.limpiar_viejos(dias=30)

        logger.info("AgenteLoop — página inicializada, entrando al loop")

    # ── Loop principal ────────────────────────────────────────────────────────

    def _loop_principal(self, page):
        """
        Ciclo infinito:
        1. Hacer un scan inicial de todos los hilos con no-leído.
        2. Esperar (pasivamente via observer) hasta que llegue algo nuevo
           o se cumpla el timeout.
        3. Repetir.
        """
        # Scan inicial al arrancar
        self._scan_y_responder(page, solo_no_leidos=False)

        while True:
            cambio = self._esperar_cambio(page, timeout_s=self.timeout_observer)

            if cambio:
                logger.info("AgenteLoop — cambio detectado en DOM, escaneando...")
                # Pequeña pausa humana antes de procesar
                time.sleep(random.uniform(1.5, 3.5))
            else:
                logger.info("AgenteLoop — timeout observer, scan periódico...")

            self._scan_y_responder(page, solo_no_leidos=cambio)

            # Pausa mínima entre ciclos para no saturar Facebook
            time.sleep(random.uniform(3, 8))

    # ── Espera pasiva via observer ────────────────────────────────────────────

    def _esperar_cambio(self, page, timeout_s: int, stop_event=None) -> bool:
        """
        Espera hasta `timeout_s` segundos a que el MutationObserver detecte
        un cambio en el DOM del inbox. Retorna True si hubo cambio.
        Usa polling liviano (check cada 2s) para no bloquear el proceso.
        Si stop_event se activa, retorna False inmediatamente.
        """
        inicio = time.monotonic()
        while time.monotonic() - inicio < timeout_s:
            if stop_event and stop_event.is_set():
                return False
            try:
                hubo_cambio = page.evaluate(_JS_LEER_Y_RESET)
                if hubo_cambio:
                    return True
            except Exception as e:
                logger.debug("Error evaluando observer: %s", e)
                return False  # Forzar scan manual si el JS falla
            time.sleep(2)
        return False

    def _loop_principal_con_stop(self, page, stop_event=None):
        """
        Igual que _loop_principal pero verifica stop_event en cada iteración
        para permitir un cierre limpio desde el exterior.
        Útil para modo persistente lanzado desde un hilo con threading.Event.
        """
        logger.info("AgenteLoop — modo persistente iniciado")
        self._scan_y_responder(page, solo_no_leidos=False)

        while True:
            if stop_event and stop_event.is_set():
                logger.info("AgenteLoop — stop_event recibido, cerrando...")
                break

            cambio = self._esperar_cambio(page, timeout_s=self.timeout_observer, stop_event=stop_event)

            if stop_event and stop_event.is_set():
                break

            if cambio:
                logger.info("AgenteLoop — cambio detectado en DOM, escaneando...")
                time.sleep(random.uniform(1.5, 3.5))
            else:
                logger.info("AgenteLoop — timeout observer, scan periódico...")

            self._scan_y_responder(page, solo_no_leidos=cambio)

            # Pausa mínima entre ciclos, responsiva al stop_event (1s por tick)
            ticks = random.randint(3, 8)
            for _ in range(ticks):
                if stop_event and stop_event.is_set():
                    break
                time.sleep(1)

        logger.info("AgenteLoop — bucle persistente terminado")

    # ── Scan del inbox ────────────────────────────────────────────────────────

    def _scan_y_responder(self, page, solo_no_leidos: bool = True):
        """
        Escanea el inbox y responde los hilos que lo necesitan.
        Si `solo_no_leidos=True`, solo procesa hilos con badge de no-leído.
        Si `solo_no_leidos=False`, hace un scan completo (al iniciar).
        """
        try:
            _navegar_inbox_si_necesario(page)

            # Manejar modal de PIN si apareció
            if self.bot._cerrar_modal_pin(page):
                page.wait_for_timeout(2000)

            _scroll_sidebar(page)

            if solo_no_leidos:
                hilos = self._obtener_hilos_no_leidos(page)
                logger.info("AgenteLoop — %d hilos con no-leído detectados", len(hilos))
            else:
                hilos = self._obtener_todos_los_hilos(page)
                logger.info("AgenteLoop — scan completo: %d hilos", len(hilos))

            enviados = 0
            for hilo in hilos:
                try:
                    enviados += self._procesar_hilo_mejorado(page, hilo)
                except Exception as e:
                    logger.warning("Error procesando hilo %s: %s", hilo.get("thread_id"), e)

            if enviados:
                logger.info("AgenteLoop — ciclo completado: %d respuestas enviadas", enviados)

            # Reinstalar observer por si se perdió (al navegar entre páginas)
            try:
                page.evaluate(_JS_INSTALAR_OBSERVER)
            except Exception:
                pass

        except Exception as e:
            logger.error("AgenteLoop — error en scan: %s", e)
            raise  # Re-lanzar para que _run_sesion lo atrape

    # ── Obtener hilos ─────────────────────────────────────────────────────────

    def _obtener_hilos_no_leidos(self, page) -> list[dict]:
        """
        Usa JS para detectar solo conversaciones con badge de no-leído.
        Retorna lista de dicts con {thread_id, href, label, es_e2ee}.
        """
        try:
            raw = page.evaluate(_JS_DETECTAR_NO_LEIDOS)
        except Exception as e:
            logger.warning("Error obteniendo no-leídos: %s", e)
            return []

        resultado = []
        vistos = set()
        for item in raw:
            if not item.get("tieneNoLeido"):
                continue
            m = _THREAD_RE.search(item.get("href", ""))
            if not m:
                continue
            thread_id = m.group(1)
            if thread_id in vistos:
                continue
            # Si ya respondimos el último mensaje de este hilo, skip
            # (El estado real se verifica entrando al hilo, esto es optimización)
            vistos.add(thread_id)
            resultado.append({
                "thread_id": thread_id,
                "href": item["href"],
                "label": item.get("label", ""),
                "es_e2ee": "/messages/e2ee/" in item["href"],
            })

        return resultado

    def _obtener_todos_los_hilos(self, page) -> list[dict]:
        """
        Obtiene todos los hilos visibles (para el scan inicial).
        Filtra los que ya respondimos según el preview de la sidebar.
        """
        try:
            raw = page.evaluate("""() => {
                return Array.from(document.querySelectorAll('a[href]'))
                    .filter(a => a.href.includes('/messages/t/') || a.href.includes('/messages/e2ee/t/'))
                    .map(a => ({
                        href: a.href,
                        label: (a.innerText || a.textContent || '').trim()
                    }));
            }""")
        except Exception as e:
            logger.warning("Error obteniendo todos los hilos: %s", e)
            return []

        resultado = []
        vistos = set()
        for item in raw[:self.bot.MAX_CONVERSACIONES]:
            m = _THREAD_RE.search(item.get("href", ""))
            if not m:
                continue
            thread_id = m.group(1)
            if thread_id in vistos:
                continue
            label = item.get("label", "")
            # Saltar si el último mensaje es nuestro (según el preview)
            if _nosotros_respondimos_ultimo(label):
                continue
            vistos.add(thread_id)
            resultado.append({
                "thread_id": thread_id,
                "href": item["href"],
                "label": label,
                "es_e2ee": "/messages/e2ee/" in item["href"],
            })

        return resultado

    # ── Procesar hilo con verificación de estado ──────────────────────────────

    def _procesar_hilo_mejorado(self, page, hilo: dict) -> int:
        """
        Entra al hilo, extrae mensajes y responde si corresponde.
        Usa el estado persistente para no responder dos veces al mismo mensaje.
        """
        from playwright.sync_api import TimeoutError as PWTimeout

        thread_id = hilo["thread_id"]
        label     = hilo["label"]
        es_e2ee   = hilo["es_e2ee"]

        if es_e2ee:
            url = f"{_BASE}/messages/e2ee/t/{thread_id}/"
        else:
            url = f"{_BASE}/messages/t/{thread_id}/"

        page.goto(url, timeout=20000)
        self.bot._human_noise(page)
        page.wait_for_timeout(1200)

        # Manejar PIN E2EE si aparece
        if self.bot._cerrar_modal_pin(page):
            page.wait_for_timeout(2500)

        # Wait for at least one message row to appear in the main panel.
        # E2EE chats take longer to decrypt — without this, extraction runs
        # before React renders the messages and grabs sidebar rows instead.
        try:
            page.wait_for_selector(
                '[role="main"] [role="row"]',
                timeout=10000,
                state="attached",
            )
            page.wait_for_timeout(800)
        except Exception:
            logger.warning("Hilo %s: mensajes no cargaron en 10s, intentando de todos modos", thread_id)

        # Extract the real contact name — try multiple strategies in order:
        # 1. Page title (may include "(N) " unread-count prefix)
        # 2. H1 in the chat header DOM
        # 3. Fallback to sidebar label
        import re as _re2
        contact_name = ""
        try:
            raw_title = page.title()
            # Strip leading notification count like "(3) "
            t = _re2.sub(r'^\(\d+\)\s*', '', raw_title).strip()
            for suffix in [" - Messenger", " - Facebook", " | Facebook", " | Messenger"]:
                t = t.replace(suffix, "")
            t = t.strip()
            if t and t.lower() not in ("messenger", "facebook", ""):
                contact_name = t
        except Exception:
            pass

        if not contact_name:
            try:
                contact_name = page.evaluate("""() => {
                    // Sender name is in H5[dir="auto"] inside the first received-message row.
                    // This is the most reliable source for 1:1 chats in Messenger web.
                    const main = document.querySelector('[role="main"]') || document.body;
                    for (const row of main.querySelectorAll('[role="row"]')) {
                        const raw = (row.innerText || '').trim();
                        if (/^(Has enviado|You sent)/i.test(raw)) continue;
                        const h5 = row.querySelector('H5[dir="auto"]');
                        if (h5) {
                            const t = (h5.innerText || h5.textContent || '').trim();
                            if (t && t.toLowerCase() !== 'messenger') return t;
                        }
                    }
                    return '';
                }""") or ""
            except Exception:
                pass

        if not contact_name:
            contact_name = _limpiar_label(label, thread_id)

        logger.info("Hilo %s — contact_name=%r", thread_id, contact_name)

        # Build filter set: full name + each individual name token.
        # FB Messenger renders the sender name above each message group in a
        # [role="row"] / [dir="auto"] element which the extractor picks up as a message.
        name_tokens = {t.strip().lower() for t in contact_name.split() if t.strip()}
        _NOISE = {
            "usar un código de un solo uso", "use a one-time code",
            "introduce tu pin", "enter your pin",
            "privacidad y ayuda", "privacy and help",
            "faltan algunos mensajes", "restaurar ahora", "-",
            contact_name.lower().strip(),
            *name_tokens,
        }

        mensajes = self.bot._extraer_mensajes(page)
        mensajes = [m for m in mensajes if m["texto"].lower().strip() not in _NOISE]

        if not mensajes:
            logger.info("Hilo %s — sin mensajes reales", thread_id)
            return 0

        ultimo = mensajes[-1]

        # Skip si el último mensaje es nuestro
        if ultimo.get("de_mi", False):
            logger.info("Hilo %s — último mensaje es nuestro, skip", thread_id)
            return 0

        texto_ultimo = ultimo.get("texto", "")

        # *** MEJORA CLAVE: verificar contra el estado persistente ***
        # Si ya respondimos exactamente a este mensaje, no volver a responder
        if self.estado.ya_respondido(thread_id, texto_ultimo):
            logger.info("Hilo %s — ya respondido anteriormente, skip", thread_id)
            return 0

        sender_name = contact_name

        # Generar y enviar respuesta
        respuesta = self.generar_respuesta(thread_id, sender_name, mensajes)
        if not respuesta:
            return 0

        self.bot._enviar(page, respuesta)
        logger.info("Respuesta enviada → hilo %s (%s)", thread_id, sender_name)

        # Guardar estado para no volver a responder este mensaje
        self.estado.marcar_respondido(thread_id, texto_ultimo)

        if self.on_enviado:
            try:
                self.on_enviado(thread_id, sender_name, respuesta)
            except Exception as e:
                logger.error("on_enviado callback error (hilo %s): %s", thread_id, e)

        # Loop conversacional dentro del hilo (igual que el original)
        enviados = 1 + self._loop_conversacional(page, thread_id, sender_name, mensajes, contact_name=contact_name)

        # Reinstalar observer al volver (navegar entre hilos lo puede desactivar)
        try:
            page.goto(_INBOX, timeout=15000)
            page.wait_for_timeout(800)
            page.evaluate(_JS_INSTALAR_OBSERVER)
        except Exception:
            pass

        return enviados

    # ── Loop conversacional — delegado a base_agente.loop_conversacional ────────
    def _loop_conversacional(self, page, thread_id: str, sender_name: str, mensajes_iniciales: list, contact_name: str = "") -> int:
        return loop_conversacional(
            page=page,
            extraer_fn=self.bot._extraer_mensajes,
            enviar_fn=self.bot._enviar,
            generar_respuesta=self.generar_respuesta,
            estado=self.estado,
            thread_id=thread_id,
            sender_name=sender_name,
            mensajes_iniciales=mensajes_iniciales,
            on_enviado=self.on_enviado,
            contact_name=contact_name,
        )


# ─────────────────────────────────────────────────────────────────────────────
# Ejemplo de uso mínimo (ejecutar este archivo directamente)
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s — %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("agente_loop.log", encoding="utf-8"),
        ],
    )

    # Importar tu bot original
    # Ajusta el path si es necesario
    from facebook_agente_bot import FacebookAgenteBot

    # ── Aquí va tu lógica de IA ───────────────────────────────────────────────
    def mi_cerebro(thread_id: str, sender_name: str, mensajes: list) -> str | None:
        """
        Stub de ejemplo. Reemplaza esto con tu integración real
        (OpenAI, Anthropic, base de datos, etc.)
        """
        ultimo = mensajes[-1]["texto"] if mensajes else ""
        logger.info("Cerebro recibió de %s: %r", sender_name, ultimo[:60])
        # Retorna None para no responder, o un string para responder
        return f"Hola {sender_name}, recibí tu mensaje. En breve te atiendo."

    def al_enviar(thread_id: str, sender_name: str, texto: str):
        logger.info("ENVIADO a %s: %r", sender_name, texto[:80])

    # ── Configuración ─────────────────────────────────────────────────────────
    bot = FacebookAgenteBot(
        cookies_file="cookies.json",
        headless=True,           # True para producción, False para debug
        pin=None,                # Tu PIN E2EE si lo usas
    )

    loop = AgenteLoop(
        bot=bot,
        generar_respuesta=mi_cerebro,
        on_enviado=al_enviar,
        estado_archivo="estado_bot.json",
        intervalo_idle=90,       # Scan manual cada 90s si no hay cambios
        timeout_observer=60,     # Espera 60s por el observer antes de hacer scan manual
        max_reintentos=10,       # Reintentos ante crashes
    )

    loop.run()