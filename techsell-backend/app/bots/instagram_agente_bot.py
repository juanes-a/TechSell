"""
Instagram Direct Messages agent bot (cookie-based, Playwright).

Reads unread DMs from instagram.com/direct/inbox and replies using a provided
responder function.  Cookies must be exported from an instagram.com session
(use Cookie-Editor extension on instagram.com).
"""
import json
import logging
import re
import random
from typing import Callable

from app.bots.base_agente import (
    _USER_AGENT,
    EstadoBot,
    normalizar_cookies,
    apply_stealth,
    loop_conversacional,
)

logger = logging.getLogger("ig_agente_bot")


class InstagramAgenteBot:
    BASE_URL = "https://www.instagram.com"
    MAX_CONVERSACIONES = 20

    def __init__(self, cookies_file: str, headless: bool = False, estado_archivo: str = "/tmp/ig_agente_estado.json"):
        self.cookies_file = cookies_file
        self.headless = headless
        self.estado = EstadoBot(estado_archivo)

    def _load_cookies(self, context):
        with open(self.cookies_file) as f:
            cookies = json.load(f)
        ig = [c for c in cookies if "instagram.com" in c.get("domain", "")]
        context.add_cookies(normalizar_cookies(ig if ig else cookies, default_same_site="None"))

    # ── Public entry point ─────────────────────────────────────────────────────

    def sincronizar(
        self,
        generar_respuesta: Callable[[str, str, list], str | None],
        on_enviado: Callable[[str, str, str], None] | None = None,
    ) -> int:
        """
        Open ONE browser session, scan the DM inbox, and reply where needed.

        generar_respuesta(thread_id, sender_name, mensajes) → str | None
        on_enviado(thread_id, sender_name, texto) → None   (called only on confirmed send)

        Returns the number of replies sent.
        """
        from playwright.sync_api import sync_playwright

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
                return self._ejecutar(page, generar_respuesta, on_enviado)
            finally:
                browser.close()

    # ── Internal methods ───────────────────────────────────────────────────────

    # Selectors tried in order to locate DM thread links.
    # Request tab may use /direct/t/ too but sometimes appears under different patterns.
    _THREAD_SELECTORS = [
        'a[href*="/direct/t/"]',
        'a[href*="instagram.com/direct/t/"]',
        '[role="listitem"] a[href*="/direct/"]',
        'a[href*="/direct/inbox/t/"]',
        # Request tab fallbacks
        'a[href*="/direct/pending/"]',
        'a[href*="/direct/requests/"]',
        '[role="listitem"] a[href*="/direct/t/"]',
    ]

    # Tabs to scan in the DM inbox (Primary is the default loaded tab)
    _INBOX_TABS = ["General", "Request"]
    # Tab button selectors (tried in order per tab name)
    _TAB_SELECTORS = [
        'a[role="tab"]:has-text("{name}")',
        'button[role="tab"]:has-text("{name}")',
        '[role="tab"]:has-text("{name}")',
        'a:has-text("{name}")',
    ]

    def _continuar_sesion_si_existe(self, page):
        """
        Handle Instagram's account-selector interstitial ("Continue as X").
        This appears when cookies are valid but Instagram wants explicit confirmation
        before entering the app. Click Continue and wait for the real inbox to load.
        """
        selectors = [
            'button:has-text("Continue")',
            'button:has-text("Continuar")',
            '[role="button"]:has-text("Continue")',
            '[role="button"]:has-text("Continuar")',
        ]
        for sel in selectors:
            try:
                btn = page.locator(sel).first
                btn.wait_for(timeout=3000, state="visible")
                btn.click()
                page.wait_for_timeout(3000)
                logger.info("IG bot — pantalla de selección de cuenta: 'Continue' clickeado")
                return
            except Exception:
                continue

    def _descartar_modales(self, page):
        """Dismiss common Instagram interstitials without raising on failure."""
        dismiss = [
            '[role="dialog"] button[aria-label="Close"]',
            '[role="dialog"] button[aria-label="Cerrar"]',
            'button:has-text("Not Now")',
            'button:has-text("Ahora no")',
            'button:has-text("No ahora")',
            'button:has-text("Not now")',
            'button:has-text("Turn on Notifications")',
            'button:has-text("Activar notificaciones")',
            '[role="dialog"] button:last-child',
        ]
        for sel in dismiss:
            try:
                page.locator(sel).first.click(timeout=800)
                page.wait_for_timeout(400)
                logger.debug("IG bot — modal descartado: %s", sel)
            except Exception:
                pass

    # Selectors that confirm the inbox panel has loaded (even when empty)
    _INBOX_READY_SELECTORS = [
        'input[placeholder*="earch"]',        # Search bar
        '[role="tab"]:has-text("Primary")',   # Tab bar (EN)
        '[role="tab"]:has-text("Principal")', # Tab bar (ES)
        '[role="tab"]:has-text("General")',   # Any tab visible
    ]

    def _extraer_links_tab(self, page, tab_nombre: str = "") -> list:
        """
        Return DM conversation links from the currently visible panel.

        Uses a broad JS scan over ALL elements (not just <a>) that reference
        any instagram.com/direct/ path, then normalises each href to the
        canonical /direct/t/<thread_id>/ format.

        Falls back to click-based extraction when conversations render as
        React div/button elements without traditional <a href> links (e.g.
        the Message Requests tab).

        Retries once with extra wait if nothing is found on first pass.
        """
        import tempfile

        # Match any /direct/ link that is a real conversation thread.
        # Covers: /direct/t/ID/, /direct/requests/ID/, /direct/inbox/t/ID/
        _JS = r"""
        () => {
            const THREAD_RE = /\/direct\/(?:t|requests?s?|inbox\/t)\/([^/?#]+)/;
            // Skip pure index pages (no thread ID)
            const SKIP = /\/direct\/(inbox|requests?s?|pending)\/?$/;

            const seen = new Set();
            const results = [];

            function addHref(href, labelEl) {
                if (!href || !href.includes('/direct/')) return;
                if (SKIP.test(href)) return;
                const m = href.match(THREAD_RE);
                if (!m) return;
                const threadId = m[1];
                if (seen.has(threadId)) return;
                seen.add(threadId);
                const canonical = `https://www.instagram.com/direct/t/${threadId}/`;
                const label = (
                    labelEl
                        ? ((labelEl.querySelector('[dir="auto"]') || {}).innerText
                            || labelEl.getAttribute('aria-label')
                            || (labelEl.innerText || labelEl.textContent || '').trim())
                        : ''
                ).slice(0, 120);
                results.push({ href: canonical, threadId, label });
            }

            // 1) Standard <a href> elements
            document.querySelectorAll('a[href]').forEach(a => addHref(a.href, a));

            // 2) Any element with a non-anchor [href] attribute (rare but possible)
            document.querySelectorAll('[href]:not(a)').forEach(el => addHref(el.getAttribute('href'), el));

            // 3) Scan React onClick strings encoded in ancestor data / aria attrs
            //    that sometimes appear in request-tab conversation rows.
            document.querySelectorAll('[role="listitem"], [role="button"]').forEach(el => {
                // Check data attributes for thread IDs
                for (const attr of el.attributes) {
                    if (attr.name.startsWith('data-') && attr.value) {
                        const m = attr.value.match(THREAD_RE);
                        if (m) { addHref(`/direct/t/${m[1]}/`, el); }
                    }
                }
                // Check if any descendant anchor was missed (nested shadow-ish cases)
                el.querySelectorAll('a[href]').forEach(a => addHref(a.href, a));
            });

            return results;
        }
        """

        def _try_extract():
            try:
                links = page.evaluate(_JS)
                if links:
                    logger.info(
                        "IG bot — tab '%s': %d links (hrefs: %s)",
                        tab_nombre, len(links),
                        [l['href'] for l in links],
                    )
                return links or []
            except Exception as e:
                logger.warning("IG bot — error extrayendo links: %s", e)
                return []

        links = _try_extract()
        if links:
            return links

        # Second attempt after extra wait + scroll to trigger lazy rendering
        page.wait_for_timeout(2000)
        try:
            page.evaluate("() => { const p = document.querySelector('[role=\"main\"]'); if (p) p.scrollBy(0, 300); }")
            page.wait_for_timeout(500)
        except Exception:
            pass
        links = _try_extract()

        # Third attempt: for Request tab, try Instagram internal API first, then safe clicks
        if not links and tab_nombre.lower() in ("request", "requests", "solicitudes", "solicitud"):
            links = self._extraer_por_api(page)
            if not links:
                links = self._extraer_por_clicks(page, tab_nombre)

        if not links and tab_nombre:
            try:
                tmp = tempfile.NamedTemporaryFile(
                    suffix=".png", delete=False,
                    prefix=f"ig_tab_{tab_nombre.lower()}_"
                )
                tmp.close()
                page.screenshot(path=tmp.name)
                logger.info(
                    "IG bot — tab '%s' sin links. URL=%s screenshot=%s",
                    tab_nombre, page.url, tmp.name,
                )
            except Exception:
                pass

        return links

    # ── Instagram internal API endpoints for pending/request DMs ──────────────
    _PENDING_API_URLS = [
        "https://www.instagram.com/api/v1/direct_v2/pending-inbox/"
        "?visual_message_return_type=unseen&direction=older&seq_id=&limit=20&thread_message_limit=1",
        "https://www.instagram.com/api/v1/direct_v2/inbox/"
        "?visual_message_return_type=unseen&direction=older&seq_id=&limit=20&thread_message_limit=1&folder=pending",
    ]

    def _extraer_por_api(self, page) -> list:
        """
        Use Instagram's own internal REST API (called via fetch from within the
        authenticated page context) to list pending/request threads.

        This is the safest approach — no clicking, no risk of accidentally
        accepting or deleting requests.
        """
        _JS = r"""
        async (urls) => {
            const csrf = (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
            for (const url of urls) {
                try {
                    const resp = await fetch(url, {
                        credentials: 'include',
                        headers: {
                            'X-CSRFToken': csrf,
                            'X-IG-App-ID': '936619743392459',
                            'X-Requested-With': 'XMLHttpRequest',
                            'Accept': '*/*',
                        },
                    });
                    if (!resp.ok) continue;
                    const data = await resp.json();
                    // The response has inbox.threads or pending_requests_total
                    const threads =
                        (data.inbox && data.inbox.threads) ||
                        data.threads ||
                        [];
                    if (threads.length > 0) {
                        return threads.map(t => ({
                            threadId: t.thread_id || t.thread_v2_id || '',
                            label: (
                                (t.users && t.users[0] && t.users[0].username) ||
                                (t.thread_title) || ''
                            ),
                        })).filter(t => t.threadId);
                    }
                } catch (e) {
                    // try next URL
                }
            }
            return [];
        }
        """
        try:
            items = page.evaluate(_JS, self._PENDING_API_URLS)
            if items:
                links = []
                for item in items:
                    tid = item.get("threadId", "")
                    if tid:
                        links.append({
                            "href": f"https://www.instagram.com/direct/t/{tid}/",
                            "threadId": tid,
                            "label": item.get("label", ""),
                        })
                if links:
                    logger.info(
                        "IG bot — API-extractor: %d hilos pendientes (%s)",
                        len(links), [l["threadId"] for l in links],
                    )
                return links
        except Exception as e:
            logger.warning("IG bot — API-extractor error: %s", e)

        return []

    def _extraer_por_clicks(self, page, tab_nombre: str) -> list:
        """
        Last-resort fallback: click only elements that look like real conversation
        cards (must have an avatar img + meaningful text, must NOT be navigation/
        action buttons).  Reads the URL after each click to extract the thread ID.
        """
        import re as _re

        # Only match elements that are clearly conversation rows:
        # - Have an avatar <img alt="..."> (profile picture)
        # - Are in the left sidebar (rect.left < 480)
        # - Are NOT bottom-of-screen buttons (Delete all, etc.)
        # - Do NOT match known non-conversation text patterns
        _JS_ITEMS = r"""
        () => {
            const items = [];
            const seen = new Set();
            const SKIP_TEXT = /^(hidden requests?|delete all|decide who|chats will|open a chat|message requests?)\b/i;
            const vph = window.innerHeight;

            document.querySelectorAll('[role="listitem"]').forEach(el => {
                const rect = el.getBoundingClientRect();
                if (rect.left > 480 || rect.width < 40 || rect.height < 35) return;
                if (rect.top < 50 || rect.top > vph - 60) return;  // avoid top nav + bottom buttons
                // Must have an avatar image (distinguishes convos from nav/action rows)
                if (!el.querySelector('img[alt]')) return;
                const text = (el.textContent || '').trim();
                if (!text || text.length < 2) return;
                if (SKIP_TEXT.test(text)) return;
                const key = String(Math.round(rect.top));
                if (seen.has(key)) return;
                seen.add(key);
                items.push({
                    text: text.slice(0, 120),
                    cx: Math.round(rect.left + rect.width / 2),
                    cy: Math.round(rect.top + rect.height / 2),
                });
            });

            return items.slice(0, 10);
        }
        """

        try:
            items = page.evaluate(_JS_ITEMS)
        except Exception as e:
            logger.warning("IG bot — click-extractor JS error: %s", e)
            return []

        if not items:
            logger.debug("IG bot — click-extractor: 0 candidatos en '%s'", tab_nombre)
            return []

        logger.info("IG bot — click-extractor: %d candidatos en '%s'", len(items), tab_nombre)

        origin_url = page.url
        links: list[dict] = []
        seen_ids: set[str] = set()

        for item in items:
            try:
                page.mouse.click(item["cx"], item["cy"])
                page.wait_for_timeout(2500)

                new_url = page.url
                m = _re.search(r"/direct/(?:t|requests?)/([\w]+)", new_url)
                if m:
                    thread_id = m.group(1)
                    if thread_id not in seen_ids:
                        seen_ids.add(thread_id)
                        canonical = f"https://www.instagram.com/direct/t/{thread_id}/"
                        links.append({"href": canonical, "threadId": thread_id, "label": item["text"]})
                        logger.info("IG bot — click-extractor: hilo %s ← %s", thread_id, item["text"][:40])
                else:
                    logger.debug("IG bot — click (%d,%d) no cambió URL: %s", item["cx"], item["cy"], new_url)

                page.goto(origin_url, timeout=20000, wait_until="domcontentloaded")
                page.wait_for_timeout(1800)
            except Exception as e:
                logger.warning("IG bot — click-extractor error '%s': %s", item.get("text", "")[:30], e)
                try:
                    page.goto(origin_url, timeout=15000, wait_until="domcontentloaded")
                    page.wait_for_timeout(1500)
                except Exception:
                    pass

        return links

    def _click_tab(self, page, nombre: str) -> bool:
        """Click an inbox tab by name. Returns True if found and clicked."""
        for tmpl in self._TAB_SELECTORS:
            sel = tmpl.format(name=nombre)
            try:
                el = page.locator(sel).first
                el.click(timeout=3000)
                # Wait for tab content to settle
                page.wait_for_timeout(2500)
                logger.info("IG bot — tab '%s' activada", nombre)
                return True
            except Exception:
                continue

        # Fallback: navigate directly for the Request tab (no tab button visible)
        if nombre.lower() in ("request", "requests", "solicitudes", "solicitud"):
            try:
                page.goto(
                    f"{self.BASE_URL}/direct/requests/",
                    timeout=20000,
                    wait_until="domcontentloaded",
                )
                page.wait_for_timeout(2500)
                self._descartar_modales(page)
                logger.info("IG bot — tab '%s' activada (navegación directa)", nombre)
                return True
            except Exception as e:
                logger.warning("IG bot — navegación directa a Request falló: %s", e)

        logger.debug("IG bot — tab '%s' no encontrada", nombre)
        return False

    def _ejecutar(self, page, generar_respuesta: Callable, on_enviado: Callable | None = None) -> int:
        import tempfile

        page.goto(f"{self.BASE_URL}/direct/inbox/", timeout=40000, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)

        # Instagram may show an account-selector screen ("Continue as compu_mora")
        # before actually entering the app. Click Continue if present.
        self._continuar_sesion_si_existe(page)

        # Instagram may show a login wall or redirect
        current = page.url
        if "accounts/login" in current or "challenge" in current:
            raise ValueError("Cookies de Instagram inválidas o expiradas. Actualiza las cookies del Agente IG.")

        # Dismiss modals before checking inbox
        self._descartar_modales(page)
        page.wait_for_timeout(800)

        # ── Wait for inbox panel to be ready (independent of whether it has chats) ──
        inbox_listo = False
        for sel in self._INBOX_READY_SELECTORS:
            try:
                page.wait_for_selector(sel, timeout=20000)
                inbox_listo = True
                logger.info("IG bot — inbox listo (selector: %s)", sel)
                break
            except Exception:
                logger.debug("IG bot — selector inbox no encontrado: %s", sel)

        if not inbox_listo:
            try:
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False, prefix="ig_inbox_fail_")
                tmp.close()
                page.screenshot(path=tmp.name)
                logger.error(
                    "IG bot — inbox no cargó. URL=%s título=%r screenshot=%s",
                    page.url, page.title(), tmp.name,
                )
            except Exception:
                logger.error("IG bot — inbox no cargó. URL=%s título=%r", page.url, page.title())
            raise ValueError(
                "El inbox de Instagram no cargó a tiempo. "
                "Puede que la sesión haya expirado o que Instagram esté mostrando un modal. "
                "Intenta actualizar las cookies."
            )

        # ── Recopilar links de TODAS las tabs (Primary puede estar vacía) ────
        all_links: list[dict] = self._extraer_links_tab(page, "Primary")
        logger.info("IG bot — Primary: %d conversaciones", len(all_links))

        seen_hrefs: set[str] = {l["href"] for l in all_links}

        for tab_nombre in self._INBOX_TABS:
            if not self._click_tab(page, tab_nombre):
                continue
            nuevos = self._extraer_links_tab(page, tab_nombre)
            agregados = 0
            for link in nuevos:
                if link["href"] not in seen_hrefs:
                    seen_hrefs.add(link["href"])
                    all_links.append(link)
                    agregados += 1
            logger.info("IG bot — %s: %d conversaciones (+%d nuevas)", tab_nombre, len(nuevos), agregados)

        logger.info("IG bot — total combinado: %d conversaciones", len(all_links))

        # ── Procesar todas las conversaciones ─────────────────────────────────
        seen_ids: set[str] = set()
        enviados = 0

        for link in all_links[:self.MAX_CONVERSACIONES]:
            thread_id = link.get("threadId") or ""
            if not thread_id:
                logger.debug("IG bot — link sin threadId, saltado: %s", link.get("href"))
                continue
            if thread_id in seen_ids:
                continue
            seen_ids.add(thread_id)

            logger.info("IG bot — procesando hilo %s (%s)", thread_id, (link.get("label") or "")[:40])
            try:
                enviados += self._procesar_hilo(page, thread_id, link.get("label", ""), generar_respuesta, on_enviado)
            except Exception as e:
                logger.warning("Error procesando hilo ig/%s: %s", thread_id, e)

        logger.info("IG bot — sync completado: %d respuestas enviadas", enviados)
        return enviados

    def _aceptar_request_si_existe(self, page) -> bool:
        """
        UI fallback: click the Accept button if visible.
        Primary acceptance is done via _aceptar_via_api before calling this.
        """
        selectors = [
            'button:has-text("Accept")', 'button:has-text("Aceptar")',
            'button:has-text("Allow")', 'button:has-text("Permitir")',
            '[role="button"]:has-text("Accept")', '[role="button"]:has-text("Aceptar")',
            'div[role="button"]:has-text("Accept")', 'div[role="button"]:has-text("Aceptar")',
            '[aria-label*="Accept"]', '[aria-label*="Aceptar"]',
        ]
        for sel in selectors:
            try:
                btn = page.locator(sel).first
                btn.click(timeout=1500)
                page.wait_for_timeout(2000)
                logger.info("IG bot — UI accept click (selector: %s)", sel)
                return True
            except Exception:
                pass
        return False

    def _aceptar_via_api(self, page, thread_id: str) -> bool:
        """Accept a pending message request via Instagram's internal API."""
        _JS = """
        async (thread_id) => {
            const csrf = (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
            try {
                const resp = await fetch(
                    `https://www.instagram.com/api/v1/direct_v2/threads/${thread_id}/approve/`,
                    {
                        method: 'POST',
                        credentials: 'include',
                        headers: {
                            'X-CSRFToken': csrf,
                            'X-IG-App-ID': '936619743392459',
                            'X-Requested-With': 'XMLHttpRequest',
                            'Content-Type': 'application/x-www-form-urlencoded',
                        },
                        body: '',
                    }
                );
                return { status: resp.status, ok: resp.ok };
            } catch(e) {
                return { status: 0, ok: false, error: String(e) };
            }
        }
        """
        try:
            result = page.evaluate(_JS, thread_id)
            if result.get("ok"):
                logger.info("IG bot — solicitud aceptada via API (status %d)", result.get("status"))
                return True
            logger.warning("IG bot — API accept falló: status=%d", result.get("status"))
            return False
        except Exception as e:
            logger.warning("IG bot — API accept error: %s", e)
            return False

    def _enviar_via_api(self, page, thread_id: str, texto: str) -> bool:
        """Send a DM via Instagram's internal API (no UI elements needed)."""
        _JS = """
        async ([thread_id, texto]) => {
            const csrf = (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '';
            const rnd = () => Math.random().toString(36).slice(2) + Date.now().toString(36);
            try {
                const resp = await fetch(
                    `https://www.instagram.com/api/v1/direct_v2/threads/${thread_id}/items/`,
                    {
                        method: 'POST',
                        credentials: 'include',
                        headers: {
                            'X-CSRFToken': csrf,
                            'X-IG-App-ID': '936619743392459',
                            'X-Requested-With': 'XMLHttpRequest',
                            'Content-Type': 'application/x-www-form-urlencoded',
                        },
                        body: new URLSearchParams({
                            text: texto,
                            client_context: rnd(),
                            mutation_token: rnd(),
                        }).toString(),
                    }
                );
                const data = await resp.json().catch(() => ({}));
                return { status: resp.status, ok: resp.ok, data };
            } catch(e) {
                return { status: 0, ok: false, error: String(e) };
            }
        }
        """
        try:
            result = page.evaluate(_JS, [thread_id, texto])
            if result.get("ok"):
                logger.info("IG bot — mensaje enviado via API (status %d)", result.get("status"))
                return True
            logger.warning(
                "IG bot — API send falló: status=%d data=%s",
                result.get("status"), result.get("data"),
            )
            return False
        except Exception as e:
            logger.warning("IG bot — API send error: %s", e)
            return False

    # ── Accessibility Tree agent ──────────────────────────────────────────────
    #
    # Navigation strategy:
    #   1. Extract the Accessibility Tree (aria roles, names, labels) — not raw DOM.
    #   2. Stamp every interactive node with data-claude-id="N" so Playwright can
    #      locate it without fragile CSS selectors.
    #   3. Emit a plain-text list:  [ID] - [Type] - [Text/Label]
    #   4. Send the list + task to the LLM, which returns JSON action list.
    #   5. Execute actions via data-claude-id attribute.

    _ACCESSIBILITY_TREE_JS = r"""
    () => {
        // Remove stale markers from any previous scan
        document.querySelectorAll('[data-claude-id]').forEach(el => {
            el.removeAttribute('data-claude-id');
        });

        const INTERACTIVE_TAGS  = ['a', 'button', 'input', 'textarea', 'select'];
        const INTERACTIVE_ROLES = [
            'button', 'link', 'textbox', 'combobox', 'searchbox',
            'menuitem', 'tab', 'checkbox', 'radio', 'listbox',
        ];

        const seen  = new Set();
        const items = [];
        let   id    = 1;

        // ── Accessible name (ARIA spec priority order) ───────────────────────
        function getAccessibleName(el) {
            // 1. aria-labelledby → concatenate referenced elements' text
            const labelledBy = el.getAttribute('aria-labelledby');
            if (labelledBy) {
                const parts = labelledBy.split(/\s+/)
                    .map(i => document.getElementById(i))
                    .filter(Boolean)
                    .map(e => (e.textContent || '').trim())
                    .filter(Boolean);
                if (parts.length) return parts.join(' ').slice(0, 120);
            }
            // 2. aria-label
            const ariaLabel = el.getAttribute('aria-label');
            if (ariaLabel) return ariaLabel.slice(0, 120);
            // 3. placeholder / aria-placeholder (inputs/textboxes)
            const ph = el.getAttribute('placeholder') || el.getAttribute('aria-placeholder');
            if (ph) return ph.slice(0, 120);
            // 4. title
            const title = el.getAttribute('title');
            if (title) return title.slice(0, 120);
            // 5. innerText (buttons, links, etc.)
            const text = (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
            if (text) return text.slice(0, 120);
            // 6. href (last resort for <a>)
            return (el.getAttribute('href') || '').slice(0, 120);
        }

        // ── ARIA role (explicit > implicit) ─────────────────────────────────
        function getAccessibleRole(el) {
            const explicit = el.getAttribute('role');
            if (explicit) return explicit;
            const tag  = el.tagName.toLowerCase();
            const type = (el.getAttribute('type') || '').toLowerCase();
            if (el.getAttribute('contenteditable') === 'true') return 'textbox';
            if (tag === 'a')        return 'link';
            if (tag === 'button')   return 'button';
            if (tag === 'textarea') return 'textbox';
            if (tag === 'select')   return 'listbox';
            if (tag === 'input') {
                if (type === 'submit' || type === 'button') return 'button';
                if (type === 'checkbox') return 'checkbox';
                if (type === 'radio')    return 'radio';
                return 'textbox';
            }
            return tag;
        }

        // ── Accessibility-tree visibility check ──────────────────────────────
        function isAccessible(el) {
            // Respect aria-hidden on element and all ancestors
            let node = el;
            while (node && node !== document.body) {
                if (node.getAttribute('aria-hidden') === 'true') return false;
                node = node.parentElement;
            }
            // CSS visibility
            const rect = el.getBoundingClientRect();
            if (rect.width < 2 || rect.height < 2) return false;
            const cs = window.getComputedStyle(el);
            if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return false;
            return true;
        }

        function addEl(el) {
            if (seen.has(el)) return;
            if (!isAccessible(el)) return;

            // Exclude left-nav panel (DM panel starts at ~240 px on 1280-wide viewport)
            const rect    = el.getBoundingClientRect();
            const centerX = rect.left + rect.width / 2;
            if (centerX < 240) return;

            const label = getAccessibleName(el);
            if (!label) return;    // un-labelled element is useless to the LLM

            const tipo = getAccessibleRole(el);

            seen.add(el);
            el.setAttribute('data-claude-id', String(id));
            items.push({ id, tipo, label });
            id++;
        }

        // Scan in DOM order: tags first, then by explicit role, then contenteditable
        INTERACTIVE_TAGS.forEach(tag =>
            document.querySelectorAll(tag).forEach(addEl)
        );
        INTERACTIVE_ROLES.forEach(role =>
            document.querySelectorAll(`[role="${role}"]`).forEach(addEl)
        );
        document.querySelectorAll('[contenteditable="true"]').forEach(addEl);

        return items;
    }
    """

    def _accessibility_snapshot(self, page) -> list:
        """
        Walk the page accessibility tree, stamp every interactive node with
        data-claude-id, and return a list of {id, tipo, label} dicts.
        """
        try:
            items = page.evaluate(self._ACCESSIBILITY_TREE_JS)
            logger.info("IG a11y-snapshot: %d elementos interactivos", len(items))
            for item in items:
                logger.debug("  [%d] - %s - %s", item["id"], item["tipo"], item["label"][:60])
            return items
        except Exception as e:
            logger.error("IG a11y-snapshot error: %s", e)
            return []

    def _snapshot_a_texto(self, items: list) -> str:
        """Format the accessibility snapshot as a plain-text list for the LLM.

        Format: [ID] - [Type] - [Text/Label]
        """
        lines = [f"[{it['id']}] - {it['tipo']} - \"{it['label']}\"" for it in items]
        return "\n".join(lines)

    def _ai_decidir_acciones(self, snapshot_texto: str, tarea: str) -> list:
        """
        Ask the LLM to decide which actions to take given the accessibility snapshot.
        Returns a list of action dicts:
          {"accion": "click",    "elemento": ID}
          {"accion": "escribir", "elemento": ID, "texto": "..."}
          {"accion": "enter",    "elemento": ID}
        """
        import httpx

        prompt = f"""Eres un agente que controla un navegador web.
Se te muestra el árbol de accesibilidad de la página actual de Instagram Direct Messages.
Formato de cada línea: [ID] - [Tipo de Elemento] - [Texto/Label]
Tu tarea: {tarea}

Árbol de accesibilidad visible:
{snapshot_texto}

Responde ÚNICAMENTE con un JSON array de acciones, sin texto extra, sin markdown, sin bloques de código.
Formato de cada acción:
  {{"accion": "click",    "elemento": ID}}
  {{"accion": "escribir", "elemento": ID, "texto": "el texto a escribir"}}
  {{"accion": "enter",    "elemento": ID}}

Reglas:
- Usa SOLO los IDs de elementos que aparecen en la lista.
- Si no ves un botón de aceptar solicitud, omite ese paso.
- El mensaje a enviar NO debe ir en el array — reemplázalo con el texto real de la tarea.
- Si necesitas aceptar una solicitud de mensaje: haz click en el botón de aceptar primero.
- Para enviar un mensaje: escribe en el textbox (tipo "textbox") y luego haz click en el botón Send/Enviar o presiona enter.
- No incluyas acciones para elementos de navegación (Home, Reels, etc.)."""

        # Use Groq (same provider as the rest of the app)
        from app.config import settings
        api_key = settings.groq_api_key or ""
        model   = settings.ai_model or "llama-3.3-70b-versatile"

        try:
            resp = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0,
                    "max_tokens": 400,
                },
                timeout=20,
            )
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"].strip()
            logger.info("IG DOM-agent AI response: %s", raw[:200])

            # Strip markdown code fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()

            acciones = json.loads(raw)
            return acciones if isinstance(acciones, list) else []
        except Exception as e:
            logger.error("IG DOM-agent AI error: %s", e)
            return []

    def _ejecutar_acciones(self, page, acciones: list) -> bool:
        """
        Execute the AI-decided action list using Playwright.
        Each element is located via its data-claude-id attribute —
        the same ID the LLM saw in the accessibility snapshot.
        """
        if not acciones:
            logger.warning("IG a11y-agent: lista de acciones vacía")
            return False

        exito = False
        for accion in acciones:
            elem_id = accion.get("elemento")
            act     = accion.get("accion", "").lower()
            if not elem_id:
                continue

            selector = f'[data-claude-id="{elem_id}"]'
            try:
                el = page.locator(selector).first
                el.wait_for(timeout=5000, state="visible")
            except Exception:
                logger.warning("IG a11y-agent: elemento [%s] no encontrado en DOM", elem_id)
                continue

            try:
                if act == "click":
                    el.click()
                    page.wait_for_timeout(800)
                    logger.info("IG a11y-agent: click → [%s]", elem_id)

                elif act == "escribir":
                    texto = accion.get("texto", "")
                    el.click()
                    page.wait_for_timeout(300)
                    for char in texto:
                        page.keyboard.type(char, delay=random.randint(8, 22))
                    page.wait_for_timeout(400)
                    logger.info("IG a11y-agent: escribir → [%s] (%d chars)", elem_id, len(texto))
                    exito = True  # We wrote the message — consider it a success

                elif act == "enter":
                    el.click()
                    page.wait_for_timeout(200)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(800)
                    logger.info("IG a11y-agent: enter → [%s]", elem_id)

            except Exception as e:
                logger.warning("IG a11y-agent: error ejecutando %s en [%s]: %s", act, elem_id, e)

        return exito

    def _procesar_hilo(self, page, thread_id: str, label: str, generar_respuesta: Callable, on_enviado: Callable | None = None) -> int:
        import tempfile

        page.goto(f"{self.BASE_URL}/direct/t/{thread_id}/", timeout=25000, wait_until="domcontentloaded")
        page.wait_for_timeout(2500)
        self._descartar_modales(page)

        # Canonical thread_id after potential redirect
        canonical_id = re.search(r"/direct/t/([^/?#]+)", page.url)
        canonical_id = canonical_id.group(1) if canonical_id else thread_id
        if canonical_id != thread_id:
            logger.info("IG bot — thread_id redirigido: %s → %s", thread_id, canonical_id)

        # Extract messages from the page
        mensajes = self._extraer_mensajes(page)
        logger.info(
            "IG bot — hilo %s: %d mensajes scrapeados. último: de_mi=%s texto=%r",
            canonical_id, len(mensajes),
            mensajes[-1].get("de_mi") if mensajes else "N/A",
            (mensajes[-1].get("texto", "") if mensajes else "")[:80],
        )
        if not mensajes:
            logger.info("IG bot — hilo %s: sin mensajes, saltando", canonical_id)
            return 0
        if mensajes[-1].get("de_mi", True):
            logger.info("IG bot — hilo %s: último mensaje es nuestro, saltando", canonical_id)
            return 0

        sender_name = (label or "").strip().split("\n")[0].strip() or f"Hilo {canonical_id}"

        # Dedup: skip if already replied to this exact message
        ultimo_texto = mensajes[-1].get("texto", "") if mensajes else ""
        if self.estado.ya_respondido(canonical_id, ultimo_texto):
            logger.info("IG bot — hilo %s: ya respondido, skip", canonical_id)
            return 0

        # Generate AI response text
        respuesta = generar_respuesta(canonical_id, sender_name, mensajes)
        logger.info(
            "IG bot — generar_respuesta hilo %s: tipo=%s len=%d preview=%r",
            canonical_id, type(respuesta).__name__,
            len(respuesta) if respuesta else 0,
            (respuesta or "")[:80],
        )
        if not respuesta:
            logger.warning("IG bot — hilo %s: respuesta vacía/None, saltando", canonical_id)
            return 0

        # ── Step 1: accept request if needed (using accessibility snapshot for detection) ──
        snapshot = self._accessibility_snapshot(page)
        snapshot_texto = self._snapshot_a_texto(snapshot) if snapshot else ""
        logger.info("IG a11y-agent snapshot (%d elementos):\n%s", len(snapshot), snapshot_texto)

        es_solicitud = snapshot and any(
            any(kw in it["label"].lower() for kw in ("accept", "aceptar", "allow", "permitir"))
            for it in snapshot
            if it["tipo"] in ("button", "link")
        )

        if es_solicitud:
            logger.info("IG bot — solicitud detectada en hilo %s, aceptando via API", canonical_id)
            accepted = self._aceptar_via_api(page, canonical_id)
            if not accepted:
                # Fallback: click Accept button from snapshot
                logger.warning("IG bot — API accept falló, intentando via UI")
                accept_items = [
                    it for it in snapshot
                    if it["tipo"] in ("button", "link")
                    and any(kw in it["label"].lower() for kw in ("accept", "aceptar", "allow", "permitir"))
                ]
                if accept_items:
                    self._ejecutar_acciones(page, [{"accion": "click", "elemento": accept_items[0]["id"]}])
            page.wait_for_timeout(2500)
            self._descartar_modales(page)

        # ── Step 2: send message via internal API (most reliable) ────────────
        sent = self._enviar_via_api(page, canonical_id, respuesta)
        if sent:
            logger.info("IG bot — mensaje enviado via API en hilo %s", canonical_id)
        else:
            # Fallback: use the accessibility-tree agent to type + submit via UI
            logger.warning("IG bot — API send falló en hilo %s, intentando via UI", canonical_id)
            snapshot = self._accessibility_snapshot(page)
            if not snapshot:
                logger.error("IG a11y-agent: snapshot vacío post-accept, abortando hilo %s", canonical_id)
                return 0
            snapshot_texto = self._snapshot_a_texto(snapshot)
            logger.info("IG a11y-agent snapshot UI-fallback (%d elementos):\n%s", len(snapshot), snapshot_texto)
            tarea = f"Envía este mensaje en el textbox de mensaje: {respuesta}"
            acciones = self._ai_decidir_acciones(snapshot_texto, tarea)
            logger.info("IG a11y-agent acciones decididas: %s", acciones)
            sent = self._ejecutar_acciones(page, acciones)

        # Screenshot post-send for debugging
        try:
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False, prefix="ig_post_send_")
            tmp.close()
            page.screenshot(path=tmp.name)
            logger.info("IG bot — screenshot post-send: %s", tmp.name)
        except Exception:
            pass

        if sent:
            logger.info("IG bot — respuesta confirmada en hilo %s", canonical_id)
            self.estado.marcar_respondido(canonical_id, ultimo_texto)
            if on_enviado:
                try:
                    on_enviado(canonical_id, sender_name, respuesta)
                except Exception as e:
                    logger.error("IG on_enviado callback error (hilo %s): %s", canonical_id, e)
            extra = loop_conversacional(
                page=page,
                extraer_fn=self._extraer_mensajes,
                enviar_fn=self._enviar,
                generar_respuesta=generar_respuesta,
                estado=self.estado,
                thread_id=canonical_id,
                sender_name=sender_name,
                mensajes_iniciales=mensajes,
                on_enviado=on_enviado,
                contact_name=sender_name,
            )
            return 1 + extra

        logger.error("IG bot — no se confirmó envío en hilo %s (ni API ni UI)", canonical_id)
        return 0

    def _extraer_mensajes(self, page) -> list:
        """
        Extract visible messages using viewport position to determine direction.
        Right-aligned = from us, left-aligned = from them.
        """
        return page.evaluate(r"""
            () => {
                const pageW = window.innerWidth || 1280;
                const seen  = new Set();
                const msgs  = [];
                
                // Usar selectores semánticos más estables
                const items = document.querySelectorAll('[role="none"] [dir="auto"]');
                
                items.forEach(el => {
                    const text = (el.textContent || '').trim();
                    if (!text || text.length > 2000 || text.length < 1) return;

                    const rect = el.getBoundingClientRect();
                    if (rect.width < 1 || rect.height < 1) return;
                    
                    // Evitar leer el input del chat como mensaje
                    const isInput = el.closest('[role="textbox"]') || el.closest('textarea');
                    if (isInput) return;

                    const key = text.slice(0, 80);
                    if (seen.has(key)) return;
                    seen.add(key);

                    const centerX = rect.left + rect.width / 2;
                    const de_mi   = centerX > pageW * 0.5;

                    msgs.push({ texto: text, de_mi });
                });

                return msgs.slice(-25);
            }
        """)

    # Selectors for the message compose input (in priority order).
    # Scoped to avoid matching the search box in the sidebar.
    _MSG_INPUT_SELECTORS = [
        # Most specific — contenteditable textbox that is NOT the search bar
        'div[contenteditable="true"][role="textbox"]:not([aria-label*="earch"]):not([aria-label*="usca"])',
        # aria-label variants (EN + ES)
        'div[aria-label="Message"][contenteditable="true"]',
        'div[aria-label="Mensaje"][contenteditable="true"]',
        '[aria-label*="Message"][contenteditable="true"]',
        '[aria-label*="Mensaje"][contenteditable="true"]',
        # Lexical editor used in newer Instagram redesign
        'div[data-lexical-editor="true"]',
        # Textarea fallback (older layout)
        'textarea[placeholder]',
        # Last resort — any textbox (could still be wrong element)
        '[role="textbox"]',
    ]

    # Send button selectors (tried after typing)
    _SEND_BTN_SELECTORS = [
        'button[type="submit"]',
        '[aria-label*="Send"]',
        '[aria-label*="Enviar"]',
        'button:has(svg[aria-label*="Send"])',
        'button:has(svg[aria-label*="Enviar"])',
        'div[role="button"][tabindex="0"]:has(svg)',
    ]

    def _enviar(self, page, texto: str):
        from playwright.sync_api import TimeoutError as _PWTimeout

        input_el = None
        matched_sel = None
        for sel in self._MSG_INPUT_SELECTORS:
            try:
                el = page.locator(sel).first
                el.wait_for(timeout=4000, state="visible")
                input_el = el
                matched_sel = sel
                break
            except _PWTimeout:
                continue

        if not input_el:
            raise ValueError("No se encontró el campo de texto en Instagram DMs")

        logger.info("IG bot — input encontrado con selector: %s", matched_sel)

        input_el.click()
        page.wait_for_timeout(400)

        # Limpia cualquier contenido residual
        page.keyboard.press("Control+a")
        page.wait_for_timeout(100)

        # Escribe el mensaje carácter a carácter con delay humano
        for char in texto:
            page.keyboard.type(char, delay=random.randint(8, 25))
        page.wait_for_timeout(500)

        # 1) Intentar clic en botón Send (más robusto que Enter en contenteditable)
        sent_via_button = False
        for sel in self._SEND_BTN_SELECTORS:
            try:
                btn = page.locator(sel).first
                btn.click(timeout=2000)
                sent_via_button = True
                logger.info("IG bot — mensaje enviado via botón Send (%s)", sel)
                break
            except Exception:
                continue

        # 2) Fallback: Enter
        if not sent_via_button:
            page.keyboard.press("Enter")
            logger.info("IG bot — mensaje enviado via tecla Enter (fallback)")

        page.wait_for_timeout(2000)

        # Verificar que el input quedó vacío (confirma que el mensaje fue enviado)
        try:
            content = input_el.inner_text()
            if content.strip():
                logger.warning(
                    "IG bot — input NO quedó vacío tras enviar (len=%d). "
                    "Puede que el mensaje no se haya enviado.", len(content.strip())
                )
            else:
                logger.info("IG bot — input vacío tras enviar: OK")
        except Exception:
            pass
