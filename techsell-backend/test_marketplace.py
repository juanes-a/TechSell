from playwright.sync_api import sync_playwright
import json
import time
import os
import tempfile
import requests


class FacebookMarketplaceBot:
    def __init__(self, cookies_file="fb_cookies.json"):
        self.cookies_file = cookies_file

    def _descargar_imagen(self, url: str) -> str:
        """Descarga una imagen desde una URL directa de Cloudinary a un archivo temporal."""
        # Detectar URL de colección (no es descargable directamente)
        if "collection.cloudinary.com" in url:
            raise ValueError(
                f"URL de colección no soportada: {url}\n"
                "   Usa la URL directa del archivo, ej: https://res.cloudinary.com/CLOUD/image/upload/v.../archivo.jpg\n"
                "   En TechSell: usa foto.url_cloudinary de la tabla fotos_producto"
            )

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # Verificar que la respuesta sea realmente una imagen
        content_type = response.headers.get("Content-Type", "")
        if "image" not in content_type:
            raise ValueError(
                f"La URL no devuelve una imagen (Content-Type: {content_type})\n"
                f"   URL: {url}"
            )

        # Determinar extensión por Content-Type o por la URL
        ext_map = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}
        ext = ext_map.get(content_type.split(";")[0].strip())
        if not ext:
            ext = url.split("?")[0].split(".")[-1]
            if ext not in ("jpg", "jpeg", "png", "webp"):
                ext = "jpg"

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}")
        tmp.write(response.content)
        tmp.close()
        print(f"   Descargada: {len(response.content) // 1024}KB → {tmp.name}")
        return tmp.name

    def _seleccionar_dialog(self, page, texto_buscar):
        """Selecciona una opción dentro de un role=dialog de Facebook."""
        page.wait_for_selector('[role="dialog"]', timeout=10000)
        time.sleep(1)
        opciones = page.locator('[role="dialog"] div[tabindex="0"]')
        if opciones.count() == 0:
            opciones = page.locator('[role="dialog"] div').filter(has_text=texto_buscar)
        textos = opciones.all_inner_texts()
        print(f"   Opciones disponibles: {textos}")
        elegida = next((i for i, t in enumerate(textos) if texto_buscar.lower() in t.lower()), None)
        if elegida is not None:
            opciones.nth(elegida).click()
            return textos[elegida].strip()
        else:
            opciones.first.click()
            return textos[0].strip() if textos else "?"

    def _seleccionar_listbox(self, page, texto_buscar, nth_fallback=0):
        """Selecciona una opción dentro de un role=listbox de Facebook."""
        page.wait_for_selector('[role="listbox"]', timeout=10000)
        opciones = page.locator('[role="listbox"] [role="option"]')
        textos = opciones.all_inner_texts()
        print(f"   Opciones disponibles: {textos}")
        elegida = next((i for i, t in enumerate(textos) if texto_buscar.lower() in t.lower()), None)
        if elegida is not None:
            opciones.nth(elegida).click()
            return textos[elegida].strip()
        else:
            opciones.nth(nth_fallback).click()
            return textos[nth_fallback].strip() if textos else "?"

    def _detectar_campos_disponibles(self, page) -> dict:
        """Detecta qué campos están visibles en el formulario actual."""
        campos = {
            "tiene_marca": False,
            "tiene_modelo": False,
            "tiene_sku": False,
            "indice_modelo": None,
        }

        # Verificar si existe campo Marca
        try:
            page.get_by_label("Marca").wait_for(timeout=2000)
            campos["tiene_marca"] = True
        except Exception:
            pass

        # Verificar si existe campo Modelo (combobox con modelos de teléfono)
        combos = page.locator('[role="combobox"]')
        total = combos.count()
        for i in range(total):
            try:
                combos.nth(i).click()
                page.wait_for_selector('[role="listbox"]', timeout=2000)
                opciones = page.locator('[role="listbox"] [role="option"]').all_inner_texts()
                es_modelo = any(
                    any(marca in op for marca in ["iPhone", "Samsung", "Google Pixel", "Huawei"])
                    for op in opciones
                )
                if es_modelo:
                    campos["tiene_modelo"] = True
                    campos["indice_modelo"] = i
                page.keyboard.press("Escape")
                time.sleep(0.3)
            except Exception:
                page.keyboard.press("Escape")
                continue

        return campos

    def debug_campos(self):
        """Abre el formulario, elige 'Electrónica e informática' y vuelca todos los campos visibles."""
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-gpu"])
            context = browser.new_context(viewport={"width": 1366, "height": 768}, locale="es-LA")
            with open(self.cookies_file, "r") as f:
                cookies_raw = json.load(f)
                cookies = [{"name": c["name"], "value": c["value"], "domain": c["domain"], "path": c.get("path", "/")} for c in cookies_raw]
                context.add_cookies(cookies)

            page = context.new_page()
            page.goto("https://www.facebook.com/marketplace/create/item", wait_until="domcontentloaded", timeout=40000)
            time.sleep(5)

            # Llenar título y precio para que aparezcan todos los campos
            page.locator("input:visible").nth(1).fill("Test")
            page.locator("input:visible").nth(2).fill("100")
            time.sleep(1)

            # Seleccionar categoría para que aparezcan los campos extra
            page.locator('[role="combobox"]').nth(1).click()
            self._seleccionar_dialog(page, "Electrónica e informática")
            time.sleep(2)

            print("\n⏸️  Llena manualmente cualquier campo que falte en el navegador.")
            print("   Cuando el formulario muestre TODOS los campos que quieres mapear,")
            input("   presiona ENTER aquí para capturar el estado actual...\n")

            page.screenshot(path="debug_campos.png")
            print("📸 Screenshot guardado: debug_campos.png\n")

            # Volcar todos los inputs visibles
            inputs = page.evaluate("""() => {
                const results = [];
                document.querySelectorAll('input:not([type="hidden"])').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) return;
                    // Buscar label o texto cercano
                    const label = el.getAttribute('aria-label') ||
                                  el.getAttribute('placeholder') ||
                                  el.getAttribute('name') ||
                                  el.closest('label')?.innerText?.trim() ||
                                  el.closest('[data-visualcompletion]')?.querySelector('label')?.innerText?.trim() || '';
                    results.push({
                        index: i,
                        type: el.type,
                        placeholder: el.placeholder,
                        ariaLabel: el.getAttribute('aria-label'),
                        name: el.name,
                        role: el.getAttribute('role'),
                        label_cercano: label.substring(0, 60),
                        valor: el.value
                    });
                });
                return results;
            }""")
            print("─── INPUTS ──────────────────────────────────────────")
            for inp in inputs:
                print(f"  [{inp['index']}] type={inp['type']} | placeholder='{inp['placeholder']}' | aria-label='{inp['ariaLabel']}' | label='{inp['label_cercano']}' | valor='{inp['valor']}'")

            # Volcar todos los comboboxes visibles
            combos = page.evaluate("""() => {
                const results = [];
                document.querySelectorAll('[role="combobox"]').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) return;
                    const label = el.getAttribute('aria-label') ||
                                  el.closest('label')?.innerText?.trim() ||
                                  el.previousElementSibling?.innerText?.trim() ||
                                  el.parentElement?.querySelector('label')?.innerText?.trim() || '';
                    results.push({ index: i, texto: el.innerText.trim().substring(0, 80), label: label.substring(0, 60) });
                });
                return results;
            }""")
            print("\n─── COMBOBOXES ──────────────────────────────────────")
            for cb in combos:
                print(f"  [{cb['index']}] texto='{cb['texto']}' | label='{cb['label']}'")

            # Volcar checkboxes / switches visibles
            checks = page.evaluate("""() => {
                const results = [];
                document.querySelectorAll('input[type="checkbox"], [role="checkbox"], [role="switch"]').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) return;
                    const label = el.getAttribute('aria-label') ||
                                  el.closest('label')?.innerText?.trim() ||
                                  el.parentElement?.innerText?.trim()?.substring(0, 60) || '';
                    results.push({ index: i, role: el.getAttribute('role') || el.type, checked: el.checked || el.getAttribute('aria-checked'), label: label.substring(0, 80) });
                });
                return results;
            }""")
            print("\n─── CHECKBOXES / SWITCHES ───────────────────────────")
            for ch in checks:
                print(f"  [{ch['index']}] role={ch['role']} | checked={ch['checked']} | label='{ch['label']}'")

            # Volcar contenteditable (descripción, etc.)
            editables = page.evaluate("""() => {
                const results = [];
                document.querySelectorAll('[contenteditable="true"]').forEach((el, i) => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 && rect.height === 0) return;
                    const label = el.getAttribute('aria-label') ||
                                  el.getAttribute('aria-placeholder') ||
                                  el.getAttribute('placeholder') || '';
                    results.push({ index: i, label: label.substring(0, 80), texto: el.innerText.trim().substring(0, 40) });
                });
                return results;
            }""")
            print("\n─── CONTENTEDITABLE (descripción) ───────────────────")
            for ed in editables:
                print(f"  [{ed['index']}] aria-label='{ed['label']}' | texto='{ed['texto']}'")

            print("\n✅ Debug completo — revisa debug_campos.png para ver la pantalla")
            input("\nPresiona ENTER para cerrar...")
            browser.close()

    def publicar(self, titulo, precio, marca, descripcion,
                 fotos_urls=None,      # lista de URLs de Cloudinary
                 fotos=None,           # lista de paths locales (fallback)
                 sku="",
                 etiquetas=None,       # ej. ["iPhone", "Apple", "128GB"]
                 categoria="Electrónica e informática",
                 estado="Como nuevo",
                 disponibilidad="artículo único",
                 entrega_opciones=None,
                 campos_extra=None):   # {"Modelo": "iPhone XR", ...}
        """
        Publica un producto en Facebook Marketplace.

        Params:
          - titulo, precio, marca, descripcion: datos básicos
          - categoria: texto exacto de la categoría a elegir
          - estado: texto del estado del producto
          - disponibilidad: texto del dropdown de disponibilidad
          - etiquetas: lista de strings, ej. ["iPhone", "Apple", "Smartphone"]
          - entrega_opciones: lista de textos de checkboxes a marcar,
                              ej. ["Envío", "Local"] (None = no tocar)
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, args=["--no-sandbox", "--disable-gpu"])
            context = browser.new_context(viewport={"width": 1366, "height": 768}, locale="es-LA")

            # Cookies
            with open(self.cookies_file, "r") as f:
                cookies_raw = json.load(f)
                cookies = [{"name": c["name"], "value": c["value"], "domain": c["domain"], "path": c.get("path", "/")} for c in cookies_raw]
                context.add_cookies(cookies)

            page = context.new_page()
            page.goto("https://www.facebook.com/marketplace/create/item", wait_until="domcontentloaded", timeout=40000)
            time.sleep(5)

            print(f"🚀 Publicando: {titulo}")

            # 1. TÍTULO
            page.get_by_label("Título").fill(titulo)
            print("✅ TÍTULO")

            # 2. PRECIO — usar int para evitar "150000.0" que Facebook rechaza
            precio_str = str(int(precio))
            try:
                precio_field = page.get_by_label("Precio")
                precio_field.fill(precio_str)
                print(f"✅ PRECIO: {precio_str}")
            except Exception as e:
                try:
                    page.locator("input:visible").nth(2).fill(precio_str)
                    print(f"✅ PRECIO (fallback): {precio_str}")
                except Exception as e2:
                    print(f"⚠️ PRECIO error: {e2}")
            time.sleep(1)

            # 3. CATEGORÍA — abre como role="dialog"
            page.locator('[role="combobox"]').nth(1).click()
            elegida = self._seleccionar_dialog(page, categoria)
            print(f"✅ CATEGORÍA: {elegida}")
            time.sleep(2)

            # 4. ESTADO — abre como role="listbox"
            page.locator('[role="combobox"]').nth(2).click()
            elegido = self._seleccionar_listbox(page, estado, nth_fallback=1)
            print(f"✅ ESTADO: {elegido}")
            time.sleep(1)

            # 4.5 DETECTAR CAMPOS DINÁMICOS
            time.sleep(1)
            campos_disponibles = self._detectar_campos_disponibles(page)
            print(f"📋 Campos detectados: {campos_disponibles}")

            # 5. MARCA (solo si existe en esta categoría)
            if campos_disponibles["tiene_marca"]:
                try:
                    page.get_by_label("Marca").fill(marca)
                    print(f"✅ MARCA: {marca}")
                except Exception as e:
                    print(f"⚠️ MARCA error: {e}")
                time.sleep(1)
            else:
                print("ℹ️ MARCA no disponible en esta categoría (normal)")

            # 5.1 MODELO (si existe — ej: Teléfonos móviles)
            if campos_disponibles["tiene_modelo"] and campos_disponibles["indice_modelo"] is not None:
                try:
                    # Preferir el modelo elegido por el usuario en el panel
                    modelo_buscar = (campos_extra or {}).get("Modelo", "") or titulo

                    combo_modelo = page.locator('[role="combobox"]').nth(campos_disponibles["indice_modelo"])
                    combo_modelo.click()
                    page.wait_for_selector('[role="listbox"]', timeout=5000)
                    opciones = page.locator('[role="listbox"] [role="option"]').all_inner_texts()

                    # Verificar si el modelo elegido tiene coincidencia en la lista
                    tiene_coincidencia = any(
                        any(palabra.lower() in op.lower() for palabra in modelo_buscar.split())
                        for op in opciones
                    )

                    if not tiene_coincidencia:
                        page.keyboard.press("Escape")
                        time.sleep(0.5)
                        print(f"⚠️ MODELO '{modelo_buscar}' no está en la lista de Facebook — cambiando a 'Electrónica e informática'")

                        page.locator('[role="combobox"]').nth(1).click()
                        elegida = self._seleccionar_dialog(page, "Electrónica e informática")
                        print(f"✅ CATEGORÍA cambiada a: {elegida}")
                        time.sleep(2)

                        campos_disponibles = self._detectar_campos_disponibles(page)
                        print(f"📋 Campos re-detectados: {campos_disponibles}")

                        if campos_disponibles["tiene_marca"] and marca:
                            try:
                                page.get_by_label("Marca").fill(marca)
                                print(f"✅ MARCA: {marca}")
                            except Exception:
                                pass
                    else:
                        elegido = self._seleccionar_listbox(page, modelo_buscar, nth_fallback=0)
                        print(f"✅ MODELO: {elegido}")

                except Exception as e:
                    page.keyboard.press("Escape")
                    print(f"⚠️ MODELO error: {e}")
                time.sleep(1)

            # 6. SKU (opcional)
            if sku:
                try:
                    page.get_by_label("SKU").fill(sku)
                    print(f"✅ SKU: {sku}")
                except Exception as e:
                    print(f"⚠️ SKU no encontrado: {e}")
                time.sleep(1)

            # 7. DESCRIPCIÓN — probar múltiples selectores, fallback a Tab
            desc_escrita = False

            # Intento 1: por label o placeholder
            for selector in [
                page.get_by_label("Descripción"),
                page.get_by_placeholder("Descripción"),
                page.locator('textarea:visible').first,
                page.locator('div[contenteditable="true"]').first,
            ]:
                try:
                    selector.wait_for(timeout=2000)
                    selector.scroll_into_view_if_needed()
                    selector.click()
                    selector.fill(descripcion)
                    desc_escrita = True
                    print("✅ DESCRIPCIÓN")
                    break
                except Exception:
                    continue

            # Intento 2: Tab desde el campo Marca hasta llegar a descripción
            if not desc_escrita:
                try:
                    page.get_by_label("Marca").click()
                    time.sleep(0.3)
                    for _ in range(1):  # Tab hasta descripción (1 campo después de Marca)
                        page.keyboard.press("Tab")
                        time.sleep(0.3)
                    page.keyboard.type(descripcion)
                    desc_escrita = True
                    print("✅ DESCRIPCIÓN (vía Tab)")
                except Exception as e:
                    print(f"⚠️ DESCRIPCIÓN no encontrada: {e}")
            time.sleep(1)

            # 8. DISPONIBILIDAD — buscar por contenido de opciones (robusto ante comboboxes extra por categoría)
            try:
                combos = page.locator('[role="combobox"]')
                total = combos.count()
                combo_disponibilidad = None
                for i in range(total):
                    try:
                        combos.nth(i).click()
                        page.wait_for_selector('[role="listbox"]', timeout=3000)
                        opciones = page.locator('[role="listbox"] [role="option"]').all_inner_texts()
                        if any("artículo único" in o.lower() or "disponible" in o.lower() for o in opciones):
                            elegido = self._seleccionar_listbox(page, disponibilidad)
                            print(f"✅ DISPONIBILIDAD: {elegido}")
                            combo_disponibilidad = i
                            break
                        else:
                            page.keyboard.press("Escape")
                            time.sleep(0.3)
                    except Exception:
                        page.keyboard.press("Escape")
                        continue
                if combo_disponibilidad is None:
                    print("⚠️ DISPONIBILIDAD no encontrada")
            except Exception as e:
                print(f"⚠️ DISPONIBILIDAD error: {e}")
            time.sleep(1)

            # 9. PREFERENCIAS DE ENTREGA (checkboxes confirmados por debug)
            # Opciones reales: "Encuentro en un lugar público", "Recogida en la puerta", "Entrega en la puerta"
            if entrega_opciones:
                try:
                    for opcion in entrega_opciones:
                        chk = page.get_by_role("checkbox", name=opcion)
                        if chk.count() > 0:
                            estado_actual = chk.is_checked()
                            if not estado_actual:
                                chk.click()
                            print(f"✅ ENTREGA '{opcion}': {'ya activo' if estado_actual else 'activado'}")
                        else:
                            print(f"⚠️ Checkbox '{opcion}' no encontrado")
                except Exception as e:
                    print(f"⚠️ ENTREGA no encontrada: {e}")
                time.sleep(1)

            # 10. ETIQUETAS DEL PRODUCTO
            if etiquetas:
                try:
                    # El input de etiquetas está después de descripción — buscar por label
                    tag_input = page.get_by_label("Etiquetas")
                    if tag_input.count() == 0:
                        tag_input = page.get_by_placeholder("Etiquetas")
                    for tag in etiquetas:
                        tag_input.click()
                        tag_input.fill(tag)
                        time.sleep(0.3)
                        # Intentar click en botón "+" primero, si no, Enter
                        boton_add = page.locator('button[aria-label*="gregar"], button:has-text("+")').first
                        if boton_add.count() > 0:
                            boton_add.click()
                        else:
                            page.keyboard.press("Enter")
                        time.sleep(0.4)
                    print(f"✅ ETIQUETAS: {etiquetas}")
                except Exception as e:
                    print(f"⚠️ ETIQUETAS no encontradas: {e}")
                time.sleep(1)

            # 11. FOTOS — soporta URLs de Cloudinary y paths locales
            archivos_tmp = []
            try:
                paths_fotos = []

                # Descargar desde Cloudinary si se pasan URLs
                if fotos_urls:
                    for url in fotos_urls:
                        tmp_path = self._descargar_imagen(url)
                        paths_fotos.append(tmp_path)
                        archivos_tmp.append(tmp_path)

                # Agregar paths locales directos
                if fotos:
                    for f in fotos:
                        if os.path.exists(f):
                            paths_fotos.append(f)

                if paths_fotos:
                    page.locator('input[type="file"][accept*="image"]').set_input_files(paths_fotos)
                    print(f"✅ FOTOS: {len(paths_fotos)} imagen(es) subida(s)")
                    time.sleep(5)
            except Exception as e:
                print(f"⚠️ FOTOS error: {e}")
            finally:
                # Limpiar archivos temporales descargados
                for tmp in archivos_tmp:
                    try:
                        os.unlink(tmp)
                    except Exception:
                        pass

            # 12. SIGUIENTE
            page.wait_for_function(
                "() => { const el = document.querySelector('[role=\"button\"][aria-label=\"Siguiente\"]'); return el && el.getAttribute('aria-disabled') !== 'true'; }",
                timeout=15000
            )
            page.get_by_role("button", name="Siguiente", exact=True).first.click()

            # 13. PUBLICAR
            page.wait_for_selector('button:has-text("Publicar"), [role="button"]:has-text("Publicar")', timeout=15000)
            time.sleep(1)
            page.get_by_role("button", name="Publicar").click()
            print("🎉 ¡PRODUCTO PUBLICADO!")

            time.sleep(3)
            browser.close()


# 🔥 USO
if __name__ == "__main__":
    import sys
    sys.path.insert(0, "/home/juanes/Documents/TechShell/techsell-backend")
    from app.database import SessionLocal
    from app.models.foto_producto import FotoProducto

    # Obtener URLs reales de la BD
    db = SessionLocal()
    fotos_db = db.query(FotoProducto).limit(3).all()
    urls_reales = [f.url_cloudinary for f in fotos_db]
    db.close()

    if not urls_reales:
        print("❌ No hay fotos en la BD — sube al menos una desde el panel")
        exit(1)

    print(f"📷 Usando {len(urls_reales)} foto(s) de la BD:")
    for u in urls_reales:
        print(f"   {u}")

    bot = FacebookMarketplaceBot()

    # ── MODO DEBUG: descomentar para inspeccionar campos ──
    # bot.debug_campos()
    # exit()
    # ─────────────────────────────────────────────────────

    bot.publicar(
        titulo="iPhone 14 Pro Max 256GB Deep Purple",
        precio=850,
        marca="Apple",
        sku="",
        descripcion="""iPhone 14 Pro Max 256GB Deep Purple

✅ Estado: Como nuevo
✅ Incluye caja original
✅ Batería 98%
💰 Precio: $850

¡Contáctame por WhatsApp! 📲""",
        etiquetas=["iPhone", "Apple", "Smartphone", "iOS"],
        categoria="Electrónica e informática",
        estado="Como nuevo",
        disponibilidad="artículo único",
        entrega_opciones=[
            "Recogida en la puerta",
            "Entrega en la puerta",
        ],
        fotos_urls=urls_reales,
    )
