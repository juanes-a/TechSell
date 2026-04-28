# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Instruction Files

Additional detailed guidelines live in `.claude/`:

| File | Contents |
|------|----------|
| [`.claude/design-system.md`](.claude/design-system.md) | Dark theme colors, purple accent shades, typography, spacing, card/button/input/badge/modal patterns, animations |
| [`.claude/vue-patterns.md`](.claude/vue-patterns.md) | `<script setup>` structure, props/emits conventions, Pinia store patterns (options vs composition API), Axios setup, polling, WebSocket, router guards |
| [`.claude/security.md`](.claude/security.md) | Pydantic input validation, JWT creation/RBAC dependency injection, SQL injection prevention, token masking, env vars, CORS, security checklist per endpoint |

**Always consult these files before writing frontend components or backend endpoints.**

## Project Overview

**TechSell** is a full-stack SaaS app for automating tech product sales in Colombia. It has:
- AI-powered social media post generation (Facebook/Instagram) with Grok image/video generation
- Automated customer chat with purchase-intent detection across WhatsApp, Facebook and Instagram
- Product catalog management with Cloudinary image hosting
- Multi-mode bot handoff: `bot` → `asistido` → `manual` → `pausado`
- Real-time owner notifications via WebSocket and WhatsApp personal message
- Automatic Evolution API contact labeling (`nuevo`, `comprador`, `en_espera`)
- Role-based access: `superadmin` (platform owner) and `negocio` (business client)
- **Piloto Automático**: Weekly slot-based content campaign scheduler
- **Contenido Automático**: AI-generated images/videos via Grok (xAI)
- **Instagram Stories** support
- Per-business Meta (Facebook/Instagram) credentials management
- **Facebook Marketplace**: Bot-assisted product listing via cookie-based Facebook session + AI form filling

---

## Development Commands

### Backend (FastAPI) — port 8000
```bash
cd techsell-backend
source venv/bin/activate
uvicorn app.main:app --reload
```

### Frontend (Vue 3 + Vite) — port 5173
```bash
cd techsell-frontend
npm run dev
npm run build
npm run preview
```

### Evolution API (WhatsApp gateway) — port 8081
```bash
cd ~/evolution-api-direct
npm run start:prod
```

### Database
PostgreSQL required. Connection string in `techsell-backend/.env`.
No test suite or linter configured.

### Redis — port 6380 (Docker)
```bash
docker run -d -p 6380:6379 redis   # already running
```
> Used internally by Evolution API. The FastAPI backend does NOT use Redis directly; WebSocket connection state is kept in-memory.

---

## Services & Ports

| Service | Port | Notes |
|---------|------|-------|
| FastAPI backend | 8000 | Main API |
| Vue 3 frontend | 5173 | Dev server |
| Evolution API | 8081 | WhatsApp gateway |
| PostgreSQL | 5432 | Database `techsell_db` |
| Redis (Docker) | 6380 | Used by Evolution API |

---

## Architecture

```
Vue 3 SPA (port 5173)
  └── Axios → http://127.0.0.1:8000/api/v1
        └── FastAPI (port 8000)
              ├── Routers → Services → SQLAlchemy ORM → PostgreSQL (techsell_db)
              ├── WebSocket /ws/{negocio_id} → real-time panel notifications
              └── Webhooks
                    ├── POST /webhook/meta       ← Meta Graph API (Facebook/Instagram)
                    └── POST /webhook/whatsapp   ← Evolution API (port 8081)

Evolution API (port 8081)
  └── WhatsApp Cloud API ↔ /webhook/whatsapp
```

---

## Backend (`techsell-backend/app/`)

### Core Files

| Path | Role |
|------|------|
| `main.py` | App init, CORS (localhost:5173 only), 15 routers registered, lifespan: DB migrations + superadmin seed + APScheduler + piloto job restoration |
| `config.py` | Pydantic Settings — all env vars, JWT 24h expiry |
| `database.py` | SQLAlchemy session factory + `get_db` dependency |
| `dependencies.py` | `get_current_user` JWT dependency + `require_superadmin` RBAC |

### Models (`models/`)

| Model | Table | Key fields |
|-------|-------|------------|
| `Usuario` | `usuarios` | `id`, `nombre`, `email`, `password_hash`, `rol` (`superadmin`/`negocio`), `activo`, `whatsapp_instance`, `whatsapp_number`, `whatsapp_connected`, `meta_page_id` |
| `Producto` | `productos` | `id`, `negocio_id`, `nombre`, `categoria_id`, `marca`, `modelo`, `precio`, `precio_negociable`, `precio_minimo`, `descripcion_tecnica`, `estado` (`disponible`/`reservado`/`vendido`/`pausado`) |
| `FotoProducto` | `fotos_producto` | `id`, `producto_id`, `url_cloudinary`, `es_principal`, `orden` |
| `Publicacion` | `publicaciones` | `id`, `producto_id`, `negocio_id`, `plataforma`, `texto_generado`, `estado` (`borrador`/`programada`/`lista`/`publicado`/`eliminado`), `meta_post_id`, `publicado_en`, `eliminar_en`, `formato`, `tipo_publicacion` (`post`/`reel`/`story`), `imagen_url`, `video_url`, `piloto_id`, `piloto_slot_key`, `auto_publicar`, `publicar_en`, `contenido_automatico_id` |
| `Categoria` | `categorias` | `id`, `nombre`, `emoji` (default "📦"), `negocio_id` (nullable — system or user-created) |
| `PerfilNegocio` | `perfil_negocio` | `negocio_id` (unique FK), nombre, descripcion, `modalidad` (`presencial`/`virtual`/`ambas`), ciudad, barrio, direccion, horario, telefono, whatsapp, instagram_url, facebook_url, métodos de pago (`acepta_nequi`, `acepta_daviplata`, `acepta_transferencia`, `acepta_efectivo`, `acepta_credito`, `otros_metodos_pago`), domicilios (`hace_domicilios`, `costo_domicilio`), políticas (`politica_garantia`, `politica_devolucion`), `tono_bot` (`formal`/`casual`/`amigable`), `mensaje_bienvenida`, `preguntas_frecuentes` |
| `Conversacion` | `conversaciones` | `id`, `negocio_id`, `sender_id`, `nombre_cliente`, `plataforma` (`facebook`/`instagram`/`whatsapp`), `producto_id`, `requiere_humano`, `activa`, `modo_handoff`, `instruccion_humano` |
| `MensajeConversacion` | `mensajes_conversacion` | `id`, `conversacion_id`, `tipo` (`cliente`/`bot`/`humano`/`instruccion`), `texto` |
| `MetaConfig` | `meta_config` | `negocio_id` (unique FK), `page_access_token`, `page_id`, `app_secret`, `ig_access_token`, `ig_user_id`, `facebook_activo`, `instagram_activo` |
| `PilotoAutomatico` | `piloto_automatico` | `id`, `negocio_id`, `producto_id`, `semanas`, `slots_config` (JSON), `modo_revision` (`revisar`/`automatico`), `activo`, `semana_actual`, `total_publicaciones`, `publicaciones_generadas`, `publicaciones_exitosas`, `fecha_inicio`, `fecha_fin` |
| `ContenidoAutomatico` | `contenido_automatico` | `id`, `negocio_id`, `producto_id`, `imagen_base_url`, `idea_usuario`, `prompt_generado`, `tipo` (`imagen`/`video`), `estilo`, `formato` (`post`/`story`/`banner`), `duracion_video`, `tipo_publicacion`, `dias_semana` (JSON), `hora_publicacion`, `plataformas` (JSON), `auto_publicar`, `resultado_url`, `estado` (`pendiente`/`generando`/`listo`/`aprobado`/`publicado`/`error`), `error_mensaje`, `costo_usd` |

**Key relationships**: `Producto` → `FotoProducto`/`Publicacion`/`Conversacion` (1:N). `Usuario` → `PerfilNegocio`/`MetaConfig` (1:1). `Conversacion` → `MensajeConversacion` (1:N, cascade delete). `PilotoAutomatico` → `Publicacion` (1:N via `piloto_id`).

**ModoHandoff enum**: `bot` | `asistido` | `manual` | `pausado`
- `bot` — IA responde sola
- `asistido` — IA responde usando instrucción del dueño como guía
- `manual` — dueño responde directamente, IA no interviene
- `pausado` — mensajes se guardan en BD pero no se genera respuesta ni se envía nada al cliente

### Routers (`routers/`)

| Router | Prefix | Key endpoints |
|--------|--------|--------------|
| `auth` | `/auth` | POST `/register` (superadmin only), POST `/login`, GET `/me`, GET `/negocios`, PATCH `/negocios/{id}/desactivar` |
| `categorias` | `/api/v1/categorias` | GET `/` (filtered by negocio), POST `/`, DELETE `/{id}` |
| `dashboard` | `/api/v1/dashboard` | GET `/stats` → `{total_productos, total_publicaciones, mensajes_pendientes, vendidos_mes}` |
| `productos` | `/api/v1/productos` | Full CRUD — GET `/`, GET `/{id}`, POST `/`, PUT `/{id}`, DELETE `/{id}` |
| `fotos` | `/api/v1/productos/{id}/fotos` | POST (upload, first auto-sets as principal), GET, DELETE `/{foto_id}` |
| `publicaciones` | `/api/v1/publicaciones` | CRUD + tab filter (`?tab=publicadas\|borradores\|programadas`), POST `/desde-contenido` |
| `conversaciones` | `/api/v1/conversaciones` | GET `/`, GET `/pendientes`, GET `/{id}`, POST `/mensaje`, PUT `/{id}/modo`, POST `/{id}/instruccion`, POST `/{id}/mensaje-humano` |
| `perfil` | `/api/v1/perfil` | GET `/`, POST `/`, PUT `/` |
| `meta_config` | `/api/v1/canales/meta` | GET `/`, PUT `/`, DELETE `/facebook`, DELETE `/instagram`, GET `/revelar` (unmasked tokens), POST `/test/facebook`, POST `/test/instagram` |
| `canales` | `/api/v1/canales` | GET `/whatsapp/status`, POST `/whatsapp/connect`, DELETE `/whatsapp/disconnect` |
| `piloto_automatico` | `/api/v1/piloto-automatico` | POST `/activar`, GET `/`, GET `/{id}`, PATCH `/{id}/pausar`, PATCH `/{id}/reactivar`, DELETE `/{id}` |
| `contenido_automatico` | `/api/v1/contenido-automatico` | POST `/generar-prompt`, POST `/generar`, GET `/{id}/estado`, POST `/publicar`, GET `/historial` |
| `webhook_meta` | `/webhook` | GET `/meta` (hub verification), POST `/meta` (Facebook/Instagram messages) |
| `webhook_whatsapp` | `/webhook` | POST `/whatsapp` (Evolution API events) |
| `marketplace` | `/api/v1/marketplace` | POST `/cuenta/cookies`, GET `/cuenta`, DELETE `/cuenta/cookies`, GET `/publicaciones`, POST `/publicar`, GET `/estado/{job_id}`, DELETE `/publicaciones/{id}`, GET `/categorias/{nombre}/campos`, POST `/categorias/{nombre}/campos`, POST `/mejorar-con-ia` |

### Services (`services/`)

| Service | Role |
|---------|------|
| `ai_service.py` | Multi-provider AI (Groq default, OpenAI, Anthropic, Gemini). Methods: `generar_publicacion`, `responder_cliente`, `variar_texto`, `analizar_intencion` → returns JSON with `requiere_humano` flag. All prompts in Colombian Spanish. |
| `auth_service.py` | Password hashing (bcrypt) + JWT creation/validation |
| `cloudinary_service.py` | `subir_foto(bytes, nombre)` → uploads to `techsell/productos/`. `eliminar_foto(url)` |
| `meta_service.py` | `publicar_en_facebook`, `publicar_instagram` (2-step: create container + publish), `publicar_instagram_story` |
| `notificaciones.py` | In-memory WebSocket registry `conexiones_activas: dict[int, WebSocket]`. `notificar_negocio(negocio_id, payload)` |
| `evolution_service.py` | `enviar_whatsapp(instance_name, numero, texto)` via Evolution API |
| `scheduler.py` | APScheduler (SQLAlchemyJobStore, timezone America/Bogota). Jobs: `republicar_publicaciones_antiguas` (every 24h), `publicar_publicacion_programada(publicacion_id)` (date-triggered) |
| `piloto_service.py` | `calculate_next_day`, `ejecutar_slot(piloto_id, slot_data, week)`, `_ejecutar_slot_async` (generate + optionally auto-publish) |
| `grok_service.py` | `generate_prompt(idea, producto, modo)` — modes: `llamativo`/`informativo`/`lifestyle`/`conceptual`. `async generate_image(prompt, base_url)` → returns URL + cost. `async generate_video(prompt, base_url, duracion)` |

---

## Frontend (`techsell-frontend/src/`)

### Routes (`router/index.js`)

| Path | View | Role |
|------|------|------|
| `/` | `Landing.vue` | Public |
| `/login` | `Login.vue` | Public |
| `/negocio/dashboard` | `negocio/Dashboard.vue` | negocio |
| `/negocio/productos` | `negocio/Productos.vue` | negocio |
| `/negocio/posts` | `negocio/Posts.vue` | negocio |
| `/negocio/reels` | `negocio/Reels.vue` | negocio |
| `/negocio/stories` | `negocio/Stories.vue` | negocio |
| `/negocio/mensajes` | `negocio/Mensajes.vue` | negocio |
| `/negocio/marketplace` | `negocio/MarketplaceView.vue` | negocio |
| `/negocio/Publicaciones` | redirect → `/negocio/posts` | — |
| `/negocio/publicaciones` | redirect → `/negocio/posts` | — |
| `/configuracion/negocio`         | `configuracion/ConfigNegocio.vue`        | negocio |
| `/configuracion/whatsapp`        | `configuracion/ConfigWhatsapp.vue`       | negocio |
| `/configuracion/meta`            | `configuracion/ConfigMeta.vue`           | negocio |
| `/configuracion/marketplace`     | `configuracion/ConfigMarketplace.vue`    | negocio |
| `/configuracion/agente-mensajes` | `configuracion/ConfigAgenteMensajes.vue` | negocio |
| `/superadmin/dashboard` | `superadmin/Dashboard.vue` | superadmin |
| `/superadmin/negocios` | `superadmin/Negocios.vue` | superadmin |

### API (`api/index.js`)

Two Axios instances:
- Main: `baseURL = http://127.0.0.1:8000/api/v1` (auto-attaches JWT from localStorage)
- Auth: `baseURL = http://127.0.0.1:8000` (no `/api/v1` prefix, for `/auth/*` endpoints)

### Stores (`stores/`)

| Store | Purpose |
|-------|---------|
| `productos.js` | Product CRUD + status |
| `publicaciones.js` | Publications with tab filtering + merge logic (preserves local drafts on sync) |
| `categorias.js` | Category CRUD |
| `notificaciones.js` | WebSocket manager (auto-reconnect every 5s), notification queue (auto-close 8s), vibration + audio feedback |
| `pilotoAutomatico.js` | Piloto campaign CRUD |
| `contenidoAutomatico.js` | Content generation with 3s polling until `listo`/`error` |
| `metaConfig.js` | Meta credentials CRUD, test connections |
| `marketplace.js` | Facebook Marketplace: `historial` (published listings), `cuenta` (FB session status), `publicar`, `pollEstado`, `fetchCamposCategoria`, `mejorarConIA`. API prefix: `/marketplace` |

### Components (`components/`)

| Component | Purpose |
|-----------|---------|
| `MarketplaceGrid.vue` | Reusable product grid/list for the Marketplace paso 0. Props: `products[]` (`{id, nombre, categoria, marca, precio, estado, imagen_url, precio_negociable}`). Emits: `delete(id)`, `view(id)`. Features: toggle grid/list, filter tabs (Todos/Publicados/En proceso/Con error), animated cards, pulsing badge for `en_proceso`, inline delete confirmation. No external dependencies — uses Vue 3 Transitions + Tailwind. |
| `AutomatizarContenidoModal.vue` | Modal for triggering Contenido Automático generation |
| `EditarPublicacionModal.vue` | Modal for editing an existing publication |
| `MediaEditor.vue` | Media editor for Contenido Automático — uses `contenidoAutomatico` store and `api` |
| `TextEditor.vue` | Text editor for publications — uses `publicaciones` store |

UI uses Tailwind CSS v4 with dark theme (`#0f172a`/`#1e293b` base, purple accent `#a855f7`/`#7c3aed`).

---

## Environment Variables (`techsell-backend/.env`)

```env
# Database
DATABASE_URL=postgresql://techsell_user:PASSWORD@localhost/techsell_db
SECRET_KEY=...
DEBUG=True

# Cloudinary
CLOUDINARY_CLOUD_NAME=...
CLOUDINARY_API_KEY=...
CLOUDINARY_API_SECRET=...

# AI Provider (default: groq)
AI_PROVIDER=groq
GROQ_API_KEY=...
AI_MODEL=llama-3.3-70b-versatile
# Also supported: OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY

# Grok (xAI) — image/video generation
XAI_API_KEY=...

# Meta Graph API — global fallback (per-business config stored in MetaConfig table)
META_WEBHOOK_VERIFY_TOKEN=techsell_webhook_2026
META_PAGE_ACCESS_TOKEN=...
META_PAGE_ID=...
META_IG_USER_ID=...
META_IG_ACCESS_TOKEN=...
META_APP_SECRET=...

# Evolution API (WhatsApp)
EVOLUTION_API_URL=http://localhost:8081
EVOLUTION_API_KEY=...
EVOLUTION_INSTANCE=techsell-wa

# Owner notification — personal WhatsApp number (format: 57XXXXXXXXXX)
OWNER_WHATSAPP_NUMBER=57XXXXXXXXXX
```

---

## Webhook Flow

### WhatsApp (Evolution API → `/webhook/whatsapp`)
1. Receive `messages.upsert` event
2. Ignore own messages (`fromMe`) and groups (`@g.us`)
3. Find or create `Conversacion` for `sender_id`
4. Save `MensajeConversacion` (tipo=`cliente`)
5. **First message** → label contact `nuevo` via Evolution API
6. If `modo_handoff = pausado` → save "bot pausado" message, label `en_espera`, stop
7. If `modo_handoff = manual` → stop (no response)
8. Build conversation history (exclude `instruccion` messages), call `ai_service.analizar_intencion()`
9. If `requiere_humano`:
   - Label contact `comprador`
   - Save bot reply ("conectándote con el vendedor...")
   - Notify panel via WebSocket (`cliente_interesado` event)
   - Send personal WhatsApp to `OWNER_WHATSAPP_NUMBER`
10. Else: call `ai_service.responder_cliente()` → save bot reply → send via Evolution API `sendText`

### Facebook/Instagram (Meta → `/webhook/meta`)
Same flow as WhatsApp but uses `enviar_mensaje_messenger()`. Contact labeling not applicable (Evolution API is WhatsApp-only).

---

## Conversation Modes (panel behavior)

When owner changes mode via `PUT /api/v1/conversaciones/{id}/modo`:
- Changing to `pausado` on a WhatsApp conv → calls Evolution API `updateChatLabel` with `en_espera`
- Frontend shows gray banner: *"⏸️ Bot pausado — los mensajes se guardan pero no se responden"*
- Frontend header shows ⏸️ Pausar / ▶️ Reanudar toggle button on every active conversation

---

## Piloto Automático Flow

1. POST `/api/v1/piloto-automatico/activar` with: `producto_id`, `semanas`, `slots_config` (array of `{dia, hora, plataformas}`), `modo_revision` (`revisar`/`automatico`)
2. For each (week × slot × platform): calculate `execution_time`, create `Publicacion` placeholder, schedule APScheduler job
3. When job fires: generate content via Grok, update Publicacion with image URL
   - `automatico`: publish immediately to Meta
   - `revisar`: leave in `lista` state for owner review
4. On server restart, active jobs are restored from APScheduler SQLAlchemy store

---

## Content Generation Flow (Contenido Automático)

1. POST `/generar-prompt` → Grok generates optimized prompt from user idea
2. POST `/generar` → creates `ContenidoAutomatico(estado=pendiente)`, fires background task
3. Background task: update to `generando` → call Grok API → save `resultado_url` + `costo_usd` → update to `listo`
4. Frontend polls `/{id}/estado` every 3 seconds
5. POST `/publicar` → creates `Publicacion` linked to the generated content

---

## Startup Behavior

On server start (`lifespan` in `main.py`):
1. Runs DB migrations (adds new enum values, new columns) using AUTOCOMMIT isolation
2. Creates default superadmin `admin@techsell.com` / `admin123` if not exists
3. Starts APScheduler (SQLAlchemyJobStore) and restores active piloto jobs

WebSocket: `ws://localhost:8000/ws/{negocio_id}` — panel connects on login, auto-reconnects every 5s.

---

## Project Status

### Completado ✅
- [x] Autenticación JWT con roles (superadmin / negocio)
- [x] CRUD completo de productos con fotos (Cloudinary)
- [x] Generación de publicaciones con IA (Groq/OpenAI/Anthropic/Gemini)
- [x] Chat automatizado vía Facebook/Instagram (Meta webhook)
- [x] Chat automatizado vía WhatsApp (Evolution API webhook)
- [x] Detección de intención de compra por palabras clave
- [x] Modos de handoff: bot / asistido / manual / pausado
- [x] Notificaciones en tiempo real al panel (WebSocket + audio + vibración)
- [x] Notificación al dueño por WhatsApp personal (`OWNER_WHATSAPP_NUMBER`)
- [x] Etiquetado automático de contactos en Evolution API (nuevo / comprador / en_espera)
- [x] Perfil de negocio configurable (tono, métodos de pago, domicilios, políticas)
- [x] Dashboard con métricas clave
- [x] Panel de administración superadmin (gestión de negocios)
- [x] UI completa en Vue 3 con tema oscuro
- [x] Configuración Meta por negocio (tokens enmascarados, validación por API)
- [x] Gestión de instancia WhatsApp por negocio (QR, connect, disconnect)
- [x] Piloto Automático (campañas por slots semanales con APScheduler)
- [x] Contenido Automático con Grok (imágenes/videos con polling async)
- [x] Instagram Stories (`tipo_publicacion = story`)
- [x] Publicaciones programadas (estado `programada` → auto-publish via scheduler)
- [x] Republicación automática (publicaciones >7 días → variación IA cada 24h)
- [x] Facebook Marketplace: flujo de 3 pasos (lista → selector producto → form con IA → preview/publicar), sesión via cookies JSON, campos dinámicos por categoría, estado de publicación con polling
- [x] `MarketplaceGrid.vue`: componente reutilizable grid/lista para el historial de Marketplace con filtros, animaciones, badge pulsante y confirmación inline de borrado

### Pendiente ⏳
- [ ] Verificación de Meta Webhook en producción (requiere dominio HTTPS + Meta App Review)
- [ ] Soporte multi-negocio real en webhooks (actualmente toma el primer negocio activo)
- [ ] Persistencia de WebSocket connections (actualmente in-memory — se pierde al reiniciar)
- [ ] Exportación de conversaciones / historial
- [ ] Métricas avanzadas en dashboard (conversión, tiempo de respuesta)
- [ ] Tests automatizados
- [ ] Límite de historial de conversación antes de enviar a IA (actualmente sin límite)
