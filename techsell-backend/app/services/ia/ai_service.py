import time
import logging
from app.config import settings

logger = logging.getLogger(__name__)

# Modelos Groq ordenados de mejor a peor para chat en español colombiano
MODELOS_FALLBACK_GROQ = [
    "llama-3.3-70b-versatile",                    # 1. Mejor: 70B, probado
    "meta-llama/llama-4-scout-17b-16e-instruct",  # 2. Llama 4, arquitectura nueva
    "qwen/qwen3-32b",                              # 3. 32B, excelente multilingüe
    "openai/gpt-oss-120b",                         # 4. 120B, grande
    "openai/gpt-oss-20b",                          # 5. 20B, respaldo
    "llama-3.1-8b-instant",                        # 6. Rápido pero menos capaz
]
COOLDOWN_SEGUNDOS = 8 * 60  # 5 minutos antes de reintentar el modelo principal


class AIService:
    def __init__(self):
        self.provider = settings.ai_provider
        self.modelo = settings.ai_model
        self._cooldowns: dict[str, float] = {}  # modelo -> timestamp hasta cuando está en cooldown

        if self.provider == "groq":
            from groq import Groq
            self.client = Groq(api_key=settings.groq_api_key)
        elif self.provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.openai_api_key)
        elif self.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            self.client = genai.GenerativeModel(self.modelo)
        elif self.provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def _crear_completion(self, messages: list, max_tokens: int = 1000, **kwargs):
        """
        Llama a Groq con fallback automático entre modelos cuando hay rate limit (429).
        Siempre intenta usar el mejor modelo disponible y vuelve al principal tras 5 minutos.
        """
        ahora = time.time()
        modelos_intentados = []

        for modelo in MODELOS_FALLBACK_GROQ:
            cooldown_hasta = self._cooldowns.get(modelo, 0)
            if ahora < cooldown_hasta:
                restante = int((cooldown_hasta - ahora) / 60)
                logger.debug(f"AI: {modelo} en cooldown ({restante} min restantes), saltando")
                continue

            try:
                resp = self.client.chat.completions.create(
                    model=modelo,
                    messages=messages,
                    max_tokens=max_tokens,
                    **kwargs
                )
                if modelo != MODELOS_FALLBACK_GROQ[0]:
                    logger.info(f"AI: usando modelo de respaldo [{modelo}]")
                return resp
            except Exception as e:
                err_str = str(e)
                if "429" in err_str or "rate_limit_exceeded" in err_str:
                    logger.warning(f"AI: {modelo} rate limited — enfriando {COOLDOWN_SEGUNDOS // 60} min")
                    self._cooldowns[modelo] = time.time() + COOLDOWN_SEGUNDOS
                    modelos_intentados.append(modelo)
                    continue
                raise

        # Todos en cooldown — forzar el mejor modelo de todas formas
        logger.warning("AI: todos los modelos en cooldown, forzando modelo principal")
        return self.client.chat.completions.create(
            model=MODELOS_FALLBACK_GROQ[0],
            messages=messages,
            max_tokens=max_tokens,
            **kwargs
        )

    def _llamar_ia(self, prompt: str, max_tokens: int = 1000) -> str:
        if self.provider in ["groq", "openai"]:
            messages = [{"role": "user", "content": prompt}]
            if self.provider == "groq":
                respuesta = self._crear_completion(messages, max_tokens=max_tokens)
            else:
                respuesta = self.client.chat.completions.create(
                    model=self.modelo, messages=messages, max_tokens=max_tokens
                )
            return respuesta.choices[0].message.content
        elif self.provider == "gemini":
            respuesta = self.client.generate_content(prompt)
            return respuesta.text
        elif self.provider == "anthropic":
            respuesta = self.client.messages.create(
                model=self.modelo,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
            return respuesta.content[0].text

    def generar_publicacion(self, producto: dict, plataforma: str, perfil_negocio: dict = None) -> str:
        prompt = f"""Eres un experto en ventas de tecnología en Colombia.
Genera una publicación atractiva para {plataforma} para vender este producto:

Nombre: {producto['nombre']}
Categoría: {producto['categoria']}
Marca: {producto.get('marca', 'No especificada')}
Modelo: {producto.get('modelo', 'No especificado')}
Precio: ${producto['precio']:,} COP
Precio negociable: {'Sí' if producto['precio_negociable'] else 'No'}
Descripción técnica: {producto.get('descripcion_tecnica', 'No especificada')}

La publicación debe:
- Tener un título llamativo
- Usar emojis relevantes
- Listar las specs principales con checkmarks ✅
- Mostrar el precio destacado
- Terminar con llamada a la acción
- Incluir hashtags relevantes
- Ser natural y convincente, no robótica

Responde SOLO con el texto de la publicación, sin explicaciones adicionales."""

        if perfil_negocio:
            wa = perfil_negocio.get("whatsapp")
            ciudad = perfil_negocio.get("ciudad") or ""
            barrio = perfil_negocio.get("barrio") or ""
            ubicacion = ", ".join(filter(None, [barrio, ciudad]))

            footer = "\n\nAl final de la publicación incluir exactamente:"
            if ubicacion:
                footer += f"\n📍 {ubicacion}"
            if wa:
                footer += f"\n📱 WhatsApp: https://wa.me/{wa}"
            prompt += footer

        return self._llamar_ia(prompt)

    def responder_cliente(self, mensaje_cliente: str, producto: dict) -> str:
        prompt = f"""Eres un vendedor amable y profesional de tecnología en Colombia.
Responde este mensaje de un cliente interesado en el siguiente producto:

Producto: {producto['nombre']}
Precio: ${producto['precio']:,} COP
Precio negociable: {'Sí' if producto['precio_negociable'] else 'No'}
Descripción: {producto.get('descripcion_tecnica', '')}

Mensaje del cliente: {mensaje_cliente}

Responde de forma amable, breve y natural en español colombiano.
Si el cliente quiere reservar, dile que lo conectarás con el vendedor.
Responde SOLO con el mensaje de respuesta."""

        return self._llamar_ia(prompt, max_tokens=500)

    def variar_texto(self, texto_original: str) -> str:
        prompt = f"""Tienes este texto de publicación de venta de tecnología:

{texto_original}

Genera una versión completamente diferente manteniendo la misma información
pero con redacción distinta, diferente estructura y diferentes emojis.
Responde SOLO con el nuevo texto."""

        return self._llamar_ia(prompt)

    def analizar_intencion(self, historial: list, ultimo_mensaje: str) -> dict:
        import json
        historial_txt = "\n".join([
            f"{'Cliente' if m['role'] == 'user' else 'Bot'}: {m['content']}"
            for m in historial[-6:]
        ])
        prompt = f"""Eres un clasificador de intención en conversaciones de venta. Analiza y decide si escalar al vendedor humano.

Último mensaje del cliente: "{ultimo_mensaje}"

Historial reciente:
{historial_txt}

Responde SOLO con JSON válido sin explicaciones adicionales:
{{
  "requiere_humano": true/false,
  "razon": "compra_confirmada|pregunta_sin_respuesta|ninguna",
  "confianza": "alta|media|baja"
}}

requiere_humano = true ÚNICAMENTE en estos casos exactos:
1. El cliente confirma compra de forma DEFINITIVA: "lo compro", "me lo llevo", "hago el pago", "lo reservo", "me lo quedo", "hacemos el negocio"
2. El cliente pregunta por información que NO está en el historial ni en el contexto disponible (dirección exacta, disponibilidad de stock hoy, número de contacto directo del vendedor)

requiere_humano = false en TODOS estos casos — el bot debe responder solo:
- Preguntar por precio, precio mínimo, si hay descuento
- Preguntar qué productos hay disponibles
- Decir "quiero comprarlo", "me interesa", "lo quiero" — es exploración, NO confirmación
- Preguntar especificaciones, características, estado del producto
- Preguntar por métodos de pago, domicilios, garantía
- Cualquier pregunta que el bot pueda responder con el catálogo o perfil del negocio

CRITERIO CLAVE: el bot tiene catálogo completo y perfil del negocio. Debe intentar responder SIEMPRE. Solo escala si el cliente confirma compra definitivamente o pregunta algo imposible de responder con esa información."""

        resultado = self._llamar_ia(prompt, max_tokens=120)
        try:
            resultado = resultado.strip()
            if "```" in resultado:
                resultado = resultado.split("```")[1].replace("json", "").strip()
            return json.loads(resultado)
        except Exception:
            return {"requiere_humano": False, "razon": "ninguna", "confianza": "baja"}

    def ejecutar_instruccion(self, instruccion: str, perfil_negocio: dict, ultimo_mensaje: str) -> str:
        nombre_negocio = (perfil_negocio or {}).get("nombre_negocio", "un negocio")
        prompt = f"""Eres el asistente de ventas de {nombre_negocio}.

El vendedor te dio esta instrucción exacta para responder al cliente:
"{instruccion}"

El último mensaje del cliente fue:
"{ultimo_mensaje}"

Escribe UN mensaje corto y natural al cliente ejecutando exactamente la instrucción del vendedor.
No agregues nada extra. No hagas preguntas adicionales.
Solo ejecuta la instrucción de forma natural en español colombiano."""

        return self._llamar_ia(prompt, max_tokens=200)

    def completar_simple(self, prompt: str) -> str:
        """Llamada directa al LLM sin sistema de contexto — para clasificación interna."""
        return self._llamar_ia(prompt, max_tokens=200)

    def responder_cliente_con_historial(
        self,
        historial: list,
        producto: dict,
        perfil_negocio: dict = None,
        instruccion_humano: str = None,
        catalogo: list = None,
        contexto_extra: str = "",
    ) -> str:
        precio_minimo = producto.get("precio_minimo")

        if precio_minimo:
            regla_precio_minimo = (
                f"\n- LÍMITE INTERNO (confidencial, NUNCA lo reveles al cliente): el precio mínimo es ${precio_minimo:,.0f} COP. "
                "Úsalo solo como referencia para saber hasta dónde puedes ceder. "
                "NUNCA menciones este valor, ni lo insinúes. "
                "Si el cliente ofrece menos de ese mínimo, dile con amabilidad que no es posible bajar más sin dar la cifra exacta."
            )
        else:
            regla_precio_minimo = ""

        if producto.get("precio_negociable"):
            regla_negociable = (
                "\n- El precio es negociable, pero SOLO menciona esto si el cliente pregunta directamente por descuento o rebaja."
                "\n- Estrategia de negociación: primero sostén el precio publicado. Solo cede si el cliente insiste varias veces o hace una contrapropuesta concreta."
                "\n- Si el cliente pide rebaja por primera vez, di algo como 'el precio está muy bien para lo que incluye' y resalta el valor del producto."
                "\n- Solo en segunda o tercera insistencia, ofrece un descuento pequeño sin revelar el mínimo."
                "\n- NUNCA ofrezcas el precio mínimo de entrada ni lo menciones."
            )
        else:
            regla_negociable = "\n- El precio NO es negociable. Si el cliente pide rebaja, explícalo con amabilidad y resalta el valor del producto."

        # Personalidad según tono configurado
        tono = (perfil_negocio or {}).get("tono_bot", "amigable")
        tono_desc = {
            "formal":   "Eres formal, respetuoso y usas usted. Evita expresiones coloquiales.",
            "casual":   "Eres casual y cercano, usas tú y expresiones cotidianas colombianas.",
            "amigable": "Eres amigable, entusiasta y usas emojis con moderación.",
        }.get(tono, "Eres amigable, entusiasta y usas emojis con moderación.")

        # Bloque de contexto del negocio
        if perfil_negocio:
            p = perfil_negocio
            medios_pago = ", ".join(filter(None, [
                "Nequi"         if p.get("acepta_nequi")         else None,
                "Daviplata"     if p.get("acepta_daviplata")     else None,
                "Transferencia" if p.get("acepta_transferencia") else None,
                "Efectivo"      if p.get("acepta_efectivo")      else None,
                "Crédito"       if p.get("acepta_credito")       else None,
            ])) or "No especificados"

            domicilios = "Sí" if p.get("hace_domicilios") else "No"
            if p.get("hace_domicilios") and p.get("costo_domicilio"):
                domicilios += f" (costo: ${p['costo_domicilio']:,.0f} COP)"

            lineas_perfil = [
                f"- Negocio: {p['nombre_negocio']}" if p.get("nombre_negocio") else None,
                f"- Descripción: {p['descripcion']}" if p.get("descripcion") else None,
                f"- Ciudad: {p['ciudad']}" if p.get("ciudad") else None,
                f"- Barrio: {p['barrio']}" if p.get("barrio") else None,
                f"- Modalidad: {p['modalidad']}" if p.get("modalidad") else None,
                f"- Dirección: {p['direccion']}" if p.get("direccion") else None,
                f"- Horario: {p['horario_atencion']}" if p.get("horario_atencion") else None,
                f"- WhatsApp: {p['whatsapp']}" if p.get("whatsapp") else None,
                f"- Teléfono: {p['telefono']}" if p.get("telefono") else None,
                f"- Medios de pago aceptados: {medios_pago}",
                f"- Hace domicilios: {domicilios}",
                f"- Garantía: {p['politica_garantia']}" if p.get("politica_garantia") else None,
                f"- Devoluciones: {p['politica_devolucion']}" if p.get("politica_devolucion") else None,
                f"- Preguntas frecuentes: {p['preguntas_frecuentes']}" if p.get("preguntas_frecuentes") else None,
            ]
            contexto_negocio = "\n\nInformación del negocio (úsala para responder preguntas del cliente):\n" + \
                "\n".join(l for l in lineas_perfil if l)
        else:
            contexto_negocio = ""

        # Contexto de catálogo (cuando no hay producto específico)
        if catalogo:
            contexto_catalogo = "\n\nProductos disponibles en inventario:\n"
            for p in catalogo:
                nombre_completo = p['nombre']
                if p.get("marca") and p["marca"].lower() not in nombre_completo.lower():
                    nombre_completo = f"{p['marca']} {nombre_completo}"
                if p.get("modelo") and p["modelo"].lower() not in nombre_completo.lower():
                    nombre_completo += f" {p['modelo']}"
                contexto_catalogo += f"- {nombre_completo} | ${p['precio']:,.0f} COP"
                if p.get("precio_negociable"):
                    contexto_catalogo += " (negociable)"
                if p.get("descripcion"):
                    contexto_catalogo += f" | {p['descripcion']}"
                contexto_catalogo += "\n"
        else:
            contexto_catalogo = ""

        sistema = f"""Eres el asistente de ventas de un negocio de tecnología en Colombia.
{tono_desc}
Tienes memoria de toda la conversación y respondes con contexto.
{'Producto en venta: ' + str(producto) if producto else 'El cliente puede preguntar por cualquier producto del catálogo.'}{contexto_negocio}{contexto_catalogo}

FORMATO DE RESPUESTA (muy importante):
- Mensajes cortos y fáciles de leer. Máximo 3-4 líneas por bloque de información.
- Cuando menciones varios productos o características, usa saltos de línea, una por línea:
  📱 iPhone XR — $340.000 COP (negociable)
  💻 MacBook Neo — $3.000.000 COP
- NUNCA metas toda la información en un solo párrafo largo.
- Una idea por oración. Si tienes varias cosas que decir, sepáralas en líneas distintas.
- Termina con una pregunta corta solo cuando sea natural, no siempre.
- Usa emojis con moderación para que sea visual pero no saturado.

Reglas generales:
- Responde de forma natural en español colombiano
- Recuerda lo que se dijo antes en la conversación
- Si el cliente quiere reservar o comprar, dile que lo conectarás con el vendedor
- Si el cliente pregunta por dirección, horario, pagos, domicilios o garantías, usa la información del negocio
- NUNCA inventes datos sobre ubicación, precios, horarios o disponibilidad que no estén en el contexto
- Si el cliente pregunta algo que no tienes en el contexto, dile amablemente que vas a consultar con el vendedor

Reglas estrictas de precio:
- NUNCA ofrezcas rebaja ni descuento de forma proactiva
- Si el cliente muestra interés ("me interesa", "qué tal está"), responde con las características del producto, NO con descuentos
- Solo habla de precio o negociación cuando el cliente lo pida explícitamente{regla_negociable}{regla_precio_minimo}{(f'''

INSTRUCCIÓN PRIVADA DEL VENDEDOR (NO la repitas, úsala como guía para formular tu respuesta):
{instruccion_humano}

Para formular tu respuesta:
- Usa la instrucción del vendedor como dirección principal
- Considera el historial completo de la conversación para que tu respuesta suene natural y con contexto
- Mantén el hilo de la conversación, no ignores lo que se ha dicho antes
- Habla directamente al cliente de forma natural
- No menciones que recibiste una instrucción''') if instruccion_humano else ''}{contexto_extra}"""

        if self.provider in ["groq", "openai"]:
            mensajes = [{"role": "system", "content": sistema}] + historial
            if self.provider == "groq":
                respuesta = self._crear_completion(mensajes, max_tokens=500)
            else:
                respuesta = self.client.chat.completions.create(
                    model=self.modelo, messages=mensajes, max_tokens=500
                )
            return respuesta.choices[0].message.content
        elif self.provider == "gemini":
            contexto = sistema + "\n\n" + "\n".join(
                [f"{'Cliente' if m['role'] == 'user' else 'Bot'}: {m['content']}" for m in historial]
            )
            respuesta = self.client.generate_content(contexto)
            return respuesta.text
        elif self.provider == "anthropic":
            respuesta = self.client.messages.create(
                model=self.modelo,
                max_tokens=500,
                system=sistema,
                messages=historial
            )
            return respuesta.content[0].text

    # ── Agent tool-calling loop ───────────────────────────────────────────────

    _TOOLS = [
        {
            "type": "function",
            "function": {
                "name": "listar_productos",
                "description": (
                    "Lista todos los productos disponibles en el inventario. "
                    "Úsala cuando el cliente pregunte qué productos hay, qué vendes, "
                    "qué tienes disponible, o quiera ver el catálogo."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "buscar_producto",
                "description": (
                    "Busca productos disponibles en el inventario por nombre, marca, modelo "
                    "o característica. Úsala cuando el cliente mencione un producto específico."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Nombre, marca, modelo o característica a buscar",
                        }
                    },
                    "required": ["query"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "info_negocio",
                "description": (
                    "Obtiene información específica del negocio. Úsala para responder preguntas "
                    "sobre horario, ubicación, métodos de pago, domicilios, garantía o contacto."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "campo": {
                            "type": "string",
                            "enum": [
                                "horario", "ubicacion", "pagos",
                                "domicilio", "garantia", "contacto", "descripcion",
                            ],
                            "description": "Aspecto del negocio a consultar",
                        }
                    },
                    "required": ["campo"],
                },
            },
        },
    ]

    def _ejecutar_herramienta(
        self, nombre: str, args: dict, perfil_dict: dict, catalogo: list
    ) -> str:
        def _formatear_producto(p, detalle=False):
            partes = [p['nombre']]
            if p.get("marca"):
                partes[0] = f"{p['marca']} {p['nombre']}" if p['marca'].lower() not in p['nombre'].lower() else p['nombre']
            linea = f"• {partes[0]} — ${p['precio']:,.0f} COP"
            if p.get("precio_negociable"):
                linea += " (precio negociable)"
            if p.get("precio_minimo"):
                linea += f" [mín: ${p['precio_minimo']:,.0f}]"
            if p.get("modelo") and p["modelo"].lower() not in p["nombre"].lower():
                linea += f"\n  Modelo: {p['modelo']}"
            if p.get("descripcion"):
                limit = 300 if detalle else 120
                linea += f"\n  {p['descripcion'][:limit]}"
            elif detalle:
                linea += "\n  (Sin descripción técnica registrada — contacta al vendedor para más detalles)"
            return linea

        if nombre == "listar_productos":
            if not catalogo:
                return "No hay productos disponibles en este momento."
            lines = [_formatear_producto(p) for p in catalogo[:10]]
            total = len(catalogo)
            resultado = "\n".join(lines)
            if total > 10:
                resultado += f"\n\n(Mostrando 10 de {total} productos disponibles)"
            return resultado

        if nombre == "buscar_producto":
            query = args.get("query", "").lower()
            if not query:
                return "Sin resultados (query vacía)."
            resultados = [
                p for p in catalogo
                if query in p.get("nombre", "").lower()
                or query in p.get("descripcion", "").lower()
                or query in str(p.get("categoria", "")).lower()
                or query in str(p.get("marca", "")).lower()
                or query in str(p.get("modelo", "")).lower()
            ]
            if not resultados:
                return f"No encontré productos que coincidan con '{args.get('query')}'."
            # Si es un solo resultado, mostrar detalle completo
            detalle = len(resultados) == 1
            lines = [_formatear_producto(p, detalle=detalle) for p in resultados[:6]]
            return "\n".join(lines)

        if nombre == "info_negocio":
            campo = args.get("campo", "")
            p = perfil_dict
            if campo == "horario":
                return p.get("horario") or "Horario no especificado."
            if campo == "ubicacion":
                partes = [p.get("barrio"), p.get("ciudad"), p.get("direccion")]
                return ", ".join(x for x in partes if x) or "Ubicación no especificada."
            if campo == "pagos":
                medios = [
                    m for m, k in [
                        ("Nequi", "acepta_nequi"), ("Daviplata", "acepta_daviplata"),
                        ("Transferencia", "acepta_transferencia"),
                        ("Efectivo", "acepta_efectivo"), ("Crédito", "acepta_credito"),
                    ] if p.get(k)
                ]
                otros = p.get("otros_metodos_pago")
                if otros:
                    medios.append(otros)
                return ", ".join(medios) if medios else "Métodos de pago no especificados."
            if campo == "domicilio":
                if p.get("hace_domicilios"):
                    costo = p.get("costo_domicilio")
                    return f"Sí hacemos domicilios. Costo: ${costo:,.0f} COP." if costo else "Sí hacemos domicilios (costo a convenir)."
                return "No hacemos domicilios en este momento."
            if campo == "garantia":
                return p.get("politica_garantia") or p.get("politica_devolucion") or "Consulta con el vendedor sobre garantías."
            if campo == "contacto":
                partes = []
                if p.get("whatsapp"):
                    partes.append(f"WhatsApp: {p['whatsapp']}")
                if p.get("telefono"):
                    partes.append(f"Tel: {p['telefono']}")
                return " | ".join(partes) if partes else "Contacto no especificado."
            if campo == "descripcion":
                return p.get("descripcion") or p.get("nombre_negocio") or "Negocio de tecnología en Colombia."
            return "Información no disponible."

        return f"Herramienta '{nombre}' no reconocida."

    def responder_agente_herramientas(
        self,
        historial: list,
        perfil_dict: dict,
        catalogo: list,
        max_iter: int = 5,
    ) -> str:
        """
        Agente con tool calling: el LLM decide qué información buscar antes de responder.
        Soportado en Groq y OpenAI. Fallback a responder_cliente_con_historial para otros.
        """
        if self.provider not in ("groq", "openai"):
            return self.responder_cliente_con_historial(
                historial=historial,
                producto={},
                perfil_negocio=perfil_dict,
                catalogo=catalogo,
            )

        tono = perfil_dict.get("tono_bot", "amigable")
        tono_desc = {
            "formal":   "Eres formal, respetuoso y usas 'usted'. Evita expresiones coloquiales.",
            "casual":   "Eres casual y cercano, usas 'tú' y expresiones cotidianas colombianas.",
            "amigable": "Eres amigable, entusiasta y usas emojis con moderación.",
        }.get(tono, "Eres amigable, entusiasta y usas emojis con moderación.")

        nombre_negocio = perfil_dict.get("nombre_negocio") or "el negocio"
        bienvenida = perfil_dict.get("mensaje_bienvenida") or ""
        faq = perfil_dict.get("preguntas_frecuentes") or ""

        sistema = f"""Eres el asistente de ventas de {nombre_negocio}. {tono_desc}

Tienes herramientas para buscar productos del inventario y consultar datos del negocio.

CUÁNDO USAR LAS HERRAMIENTAS (OBLIGATORIO):
- El cliente menciona un producto, marca o modelo → usa buscar_producto SIEMPRE
- El cliente pide ver el catálogo, qué tienes, qué vendes → usa listar_productos
- El cliente pide especificaciones, detalles, características → usa buscar_producto con el nombre del producto
- El cliente pregunta por precio, negociación → usa buscar_producto
- NUNCA respondas sobre un producto sin haber usado la herramienta primero

REGLAS DE RESPUESTA:
- Da respuestas CONCRETAS y DIRECTAS. Si el cliente pregunta por specs, dáselas.
- NUNCA respondas con otra pregunta si el cliente ya preguntó algo claro
- Si la herramienta no tiene descripción técnica del producto, di lo que sabes (precio, categoría) y ofrece conectarlo con el vendedor para más detalles
- Si el cliente confirma que quiere comprar o reservar, dile que lo conectas con el vendedor
- NUNCA ofrezcas descuento sin que el cliente lo pida primero
- NUNCA inventes precios o disponibilidad; usa las herramientas
- Si el cliente pide rebaja, negocia gradualmente; nunca vayas directo al mínimo
- No repitas respuestas que ya diste en el historial{(f'''
- Mensaje de bienvenida (úsalo solo la primera vez): {bienvenida}''' if bienvenida else '')}{(f'''
- Preguntas frecuentes: {faq}''' if faq else '')}

FORMATO DE MENSAJES:
- Lista de productos: un producto por línea con salto de línea entre ellos
  [emoji categoría] *Nombre*
  💰 $precio COP (negociable si aplica)
  📋 Especificación clave
- Termina con una pregunta corta solo si la conversación lo amerita
- Máximo 5 productos por mensaje
- Emojis con moderación"""

        mensajes = [{"role": "system", "content": sistema}] + list(historial)

        import json as _json
        for _ in range(max_iter):
            try:
                resp = self._crear_completion(
                    mensajes,
                    max_tokens=500,
                    tools=self._TOOLS,
                    tool_choice="auto",
                    temperature=0.7,
                )
            except Exception:
                # Modelo no soporta tool calling — responder directo
                resp = self._crear_completion(mensajes, max_tokens=500, temperature=0.7)
                return resp.choices[0].message.content or ""

            msg = resp.choices[0].message

            if not msg.tool_calls:
                return msg.content or ""

            # Add assistant message with tool calls
            mensajes.append({
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            })

            # Execute each tool and add results
            for tc in msg.tool_calls:
                try:
                    args = _json.loads(tc.function.arguments)
                except Exception:
                    args = {}
                resultado = self._ejecutar_herramienta(
                    tc.function.name, args, perfil_dict, catalogo
                )
                mensajes.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": resultado,
                })

        # Safety fallback after max_iter
        final = self._crear_completion(mensajes, max_tokens=300)
        return final.choices[0].message.content or ""


ai_service = AIService()
