<script setup>
import { ref, computed, nextTick, onMounted, onUnmounted } from 'vue'
import api from '../../api/index'

// ── Constantes ─────────────────────────────────────────────────────────
const MODOS = [
  { key: 'bot',      emoji: '🤖', label: 'Bot'      },
  { key: 'asistido', emoji: '🤝', label: 'Asistido' },
  { key: 'manual',   emoji: '👤', label: 'Manual'   },
  { key: 'pausado',  emoji: '⏸️', label: 'Pausado'  },
]
const PLATAFORMA = {
  facebook:  { icon: '📘', label: 'Facebook',  cls: 'chip-fb'  },
  instagram: { icon: '📷', label: 'Instagram', cls: 'chip-ig'  },
  whatsapp:  { icon: '💬', label: 'WhatsApp',  cls: 'chip-wa'  },
}
const FILTER_TABS = [
  { key: 'todos',      label: 'Todos'       },
  { key: 'pendientes', label: '🔥 Urgentes' },
  { key: 'whatsapp',   label: '💬 WA'       },
  { key: 'facebook',   label: '📘 FB'       },
  { key: 'instagram',  label: '📷 IG'       },
]
const AVATAR_COLORS = ['#7c3aed','#2563eb','#0891b2','#059669','#d97706','#dc2626','#db2777','#9333ea']

// ── Estado ─────────────────────────────────────────────────────────────
const conversaciones = ref([])
const convActiva     = ref(null)
const cargando       = ref(false)
const mensajeTexto   = ref('')
const respondiendo   = ref(false)
const busqueda       = ref('')
const filtro         = ref('todos')
const productos      = ref([])
const mensajesRef    = ref(null)
const inputRef       = ref(null)
const filterRowRef   = ref(null)

function onFilterWheel(e) {
  e.preventDefault()
  filterRowRef.value.scrollLeft += e.deltaY
}
const imgActiva      = ref(null)

// ── Carga inicial ───────────────────────────────────────────────────────
onMounted(async () => {
  cargando.value = true
  try {
    const [convRes, prodRes] = await Promise.all([
      api.get('/conversaciones/'),
      api.get('/productos/'),
    ])
    conversaciones.value = convRes.data
    productos.value      = prodRes.data
  } finally {
    cargando.value = false
  }
})

// ── Computed ────────────────────────────────────────────────────────────
const pendientesCount = computed(() => conversaciones.value.filter(c => c.requiere_humano).length)

const convsFiltradas = computed(() => {
  let list = conversaciones.value
  if (filtro.value === 'pendientes') list = list.filter(c => c.requiere_humano)
  else if (filtro.value !== 'todos') list = list.filter(c => c.plataforma === filtro.value)
  const q = busqueda.value.toLowerCase().trim()
  if (q) list = list.filter(c => nombreCliente(c).toLowerCase().includes(q))
  return list
})

const mensajesVisibles = computed(() =>
  [...(convActiva.value?.mensajes ?? [])].sort((a, b) => new Date(a.creado_en) - new Date(b.creado_en))
)

// Inyecta separadores de fecha entre mensajes
const mensajesConFechas = computed(() => {
  const msgs = mensajesVisibles.value
  if (!msgs.length) return []
  const result = []
  let lastDate = null
  for (const msg of msgs) {
    const d = new Date(msg.creado_en).toDateString()
    if (d !== lastDate) {
      result.push({ id: `sep-${d}`, tipo: 'separator', creado_en: msg.creado_en })
      lastDate = d
    }
    result.push(msg)
  }
  return result
})

const modo = computed(() => convActiva.value?.modo_handoff ?? 'bot')

// ── Modo handoff ────────────────────────────────────────────────────────
async function cambiarModo(nuevoModo) {
  if (!convActiva.value?.id || convActiva.value.modo_handoff === nuevoModo) return
  const anterior = convActiva.value.modo_handoff
  convActiva.value.modo_handoff = nuevoModo
  mensajeTexto.value = ''
  try {
    await api.put(`/conversaciones/${convActiva.value.id}/modo`, { modo: nuevoModo })
  } catch {
    convActiva.value.modo_handoff = anterior
  }
}

// ── Parsear texto con URLs Cloudinary ───────────────────────────────────
const CLOUDINARY_RE = /https?:\/\/[^\s]*cloudinary\.com[^\s]*/g
function parsearTexto(texto) {
  if (!texto) return [{ tipo: 'texto', valor: '' }]
  const partes = []
  let lastIndex = 0
  let match
  CLOUDINARY_RE.lastIndex = 0
  while ((match = CLOUDINARY_RE.exec(texto)) !== null) {
    if (match.index > lastIndex)
      partes.push({ tipo: 'texto', valor: texto.slice(lastIndex, match.index) })
    partes.push({ tipo: 'imagen', valor: match[0] })
    lastIndex = match.index + match[0].length
  }
  if (lastIndex < texto.length)
    partes.push({ tipo: 'texto', valor: texto.slice(lastIndex) })
  return partes.length ? partes : [{ tipo: 'texto', valor: texto }]
}

// ── Helpers ─────────────────────────────────────────────────────────────
function burbujaClase(tipo) {
  const map = { cliente: 'burbuja-cliente', bot: 'burbuja-bot', instruccion: 'burbuja-instruccion', humano: 'burbuja-humano' }
  return `burbuja ${map[tipo] ?? 'burbuja-bot'}`
}
function nombreCliente(conv)  { return conv.nombre_cliente || 'Cliente' }
function nombreProducto(id)   { return id ? (productos.value.find(p => p.id === id)?.nombre ?? null) : null }
function ultimoMensajeTexto(conv) {
  const msgs = conv.mensajes?.filter(m => m.tipo !== 'instruccion')
  return msgs?.length ? msgs.at(-1).texto : 'Sin mensajes'
}
function ultimoMensajeHora(conv) {
  const msgs = conv.mensajes
  return msgs?.length ? msgs.at(-1).creado_en : conv.creado_en
}
function strHash(str) {
  let h = 0
  for (let i = 0; i < str.length; i++) h = ((h << 5) - h + str.charCodeAt(i)) | 0
  return Math.abs(h)
}
function colorAvatar(nombre)  { return AVATAR_COLORS[strHash(nombre) % AVATAR_COLORS.length] }
function inicialAvatar(nombre){ return (nombre || 'C')[0].toUpperCase() }
function formatHora(fecha) {
  if (!fecha) return ''
  const d = new Date(fecha)
  if (d.toDateString() === new Date().toDateString())
    return d.toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit' })
  return d.toLocaleDateString('es-CO', { day: '2-digit', month: 'short' })
}
function formatFechaSep(fecha) {
  const d    = new Date(fecha)
  const hoy  = new Date()
  const ayer = new Date(hoy); ayer.setDate(hoy.getDate() - 1)
  if (d.toDateString() === hoy.toDateString())  return 'Hoy'
  if (d.toDateString() === ayer.toDateString()) return 'Ayer'
  return d.toLocaleDateString('es-CO', { weekday: 'long', day: 'numeric', month: 'long' })
}

// ── Polling ─────────────────────────────────────────────────────────────
let pollingTimer = null
function _detenerPolling() {
  if (pollingTimer) { clearInterval(pollingTimer); pollingTimer = null }
}
async function _pollMensajes() {
  if (!convActiva.value?.id) return
  try {
    const res = await api.get(`/conversaciones/${convActiva.value.id}`)
    const nuevos = res.data.mensajes ?? []
    if (nuevos.length > (convActiva.value.mensajes?.length ?? 0)) {
      convActiva.value.mensajes        = nuevos
      convActiva.value.modo_handoff    = res.data.modo_handoff
      convActiva.value.requiere_humano = res.data.requiere_humano
      await scrollAbajo()
    }
  } catch { /* ignorar errores de red */ }
}
onUnmounted(_detenerPolling)

// ── Seleccionar conversación ────────────────────────────────────────────
async function seleccionar(conv) {
  _detenerPolling()
  mensajeTexto.value = ''
  convActiva.value = conv
  await nextTick()
  await scrollAbajo()
  if (conv.id && conv.plataforma === 'whatsapp')
    pollingTimer = setInterval(_pollMensajes, 3000)
}

// ── Enviar mensaje directo (manual / pausado) ───────────────────────────
async function enviarMensajeHumano() {
  const texto = mensajeTexto.value.trim()
  if (!texto || !convActiva.value?.id) return
  mensajeTexto.value = ''
  if (inputRef.value) inputRef.value.style.height = 'auto'
  const msgLocal = { id: Date.now(), tipo: 'humano', texto, creado_en: new Date().toISOString() }
  convActiva.value.mensajes.push(msgLocal)
  await scrollAbajo()
  try {
    await api.post(`/conversaciones/${convActiva.value.id}/mensaje-humano`, { texto })
  } catch {
    convActiva.value.mensajes = convActiva.value.mensajes.filter(m => m.id !== msgLocal.id)
  }
}

// ── Enviar instrucción al bot (asistido / pausado) ──────────────────────
async function enviarInstruccion() {
  const texto = mensajeTexto.value.trim()
  if (!texto || respondiendo.value || !convActiva.value?.id) return
  mensajeTexto.value = ''
  if (inputRef.value) inputRef.value.style.height = 'auto'
  convActiva.value.mensajes.push({ id: Date.now(), tipo: 'instruccion', texto, creado_en: new Date().toISOString() })
  await scrollAbajo()
  respondiendo.value = true
  try {
    const res = await api.post(`/conversaciones/${convActiva.value.id}/instruccion`, { instruccion: texto })
    if (res.data.respuesta)
      convActiva.value.mensajes.push({ id: Date.now() + 1, tipo: 'bot', texto: res.data.respuesta, creado_en: new Date().toISOString() })
    await scrollAbajo()
  } finally {
    respondiendo.value = false
  }
}

// ── Atajos de teclado en el input ───────────────────────────────────────
function handleKeydown(e) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    if (modo.value === 'manual') enviarMensajeHumano()
    else if (modo.value === 'asistido') enviarInstruccion()
    else if (modo.value === 'pausado') enviarMensajeHumano()
  }
}

// ── Textarea auto-resize ────────────────────────────────────────────────
function ajustarTextarea(e) {
  const el = e.target
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 140) + 'px'
}

async function scrollAbajo() {
  await nextTick()
  if (mensajesRef.value) mensajesRef.value.scrollTop = mensajesRef.value.scrollHeight
}
</script>

<template>
<div class="chat-shell">

  <!-- ══════════════════════════════════════════════════════
       PANEL IZQUIERDO — Sidebar
  ══════════════════════════════════════════════════════ -->
  <div class="conv-panel">

    <!-- Header -->
    <div class="sidebar-header">
      <div class="flex items-center gap-2.5">
        <div class="w-8 h-8 rounded-xl bg-purple-600/20 flex items-center justify-center text-base shrink-0">💬</div>
        <span class="text-white font-bold text-sm tracking-tight">Mensajes</span>
        <Transition name="badge-pop">
          <span v-if="pendientesCount > 0" class="badge-count">{{ pendientesCount }}</span>
        </Transition>
      </div>
    </div>

    <!-- Filter tabs -->
    <div class="filter-row" ref="filterRowRef" @wheel.prevent="onFilterWheel">
      <button v-for="tab in FILTER_TABS" :key="tab.key"
        @click="filtro = tab.key"
        :class="['filter-tab', filtro === tab.key ? 'filter-tab-active' : '']">
        {{ tab.label }}
      </button>
    </div>

    <!-- Search -->
    <div class="search-wrap">
      <svg class="search-icon" viewBox="0 0 20 20" fill="currentColor">
        <path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd"/>
      </svg>
      <input v-model="busqueda" placeholder="Buscar conversación..." class="search-input"
        @focus="e => e.target.closest('.search-wrap').classList.add('focused')"
        @blur="e => e.target.closest('.search-wrap').classList.remove('focused')" />
      <button v-if="busqueda" @click="busqueda = ''" class="search-clear">✕</button>
    </div>

    <!-- Conv list -->
    <div class="conv-list">

      <!-- Loading skeleton -->
      <template v-if="cargando">
        <div v-for="i in 5" :key="i" class="conv-skeleton">
          <div class="skel-avatar"></div>
          <div class="skel-lines">
            <div class="skel-line skel-name"></div>
            <div class="skel-line skel-preview"></div>
          </div>
        </div>
      </template>

      <!-- Empty -->
      <div v-else-if="convsFiltradas.length === 0" class="conv-empty">
        <span class="text-3xl">{{ filtro === 'pendientes' ? '🎉' : '💬' }}</span>
        <p class="mt-2 text-white text-sm font-medium">
          {{ filtro === 'pendientes' ? 'Sin urgentes' : 'Sin conversaciones' }}
        </p>
        <p class="text-gray-500 text-xs mt-1">
          {{ busqueda ? 'Intenta con otro término' : 'Los mensajes aparecerán aquí' }}
        </p>
      </div>

      <!-- Items -->
      <TransitionGroup name="conv-item-anim" tag="div">
        <div v-for="conv in convsFiltradas" :key="conv.id"
          @click="seleccionar(conv)"
          :class="['conv-item', conv.id === convActiva?.id ? 'conv-activa' : '']">

          <!-- Avatar + plataforma badge -->
          <div class="relative shrink-0">
            <div class="avatar" :style="{ background: colorAvatar(nombreCliente(conv)) }">
              {{ inicialAvatar(nombreCliente(conv)) }}
            </div>
            <span class="plat-badge">{{ PLATAFORMA[conv.plataforma]?.icon ?? '💬' }}</span>
          </div>

          <!-- Info -->
          <div class="conv-body">
            <div class="conv-row1">
              <span class="conv-nombre">{{ nombreCliente(conv) }}</span>
              <span class="conv-hora">{{ formatHora(ultimoMensajeHora(conv)) }}</span>
            </div>
            <p class="conv-preview">{{ ultimoMensajeTexto(conv) }}</p>
          </div>

          <!-- Urgency dot -->
          <div v-if="conv.requiere_humano" class="urgency-dot" title="Requiere atención"></div>
        </div>
      </TransitionGroup>
    </div>
  </div>

  <!-- ══════════════════════════════════════════════════════
       PANEL DERECHO — Chat
  ══════════════════════════════════════════════════════ -->
  <div class="chat-area">

    <!-- Empty state -->
    <div v-if="!convActiva" class="empty-state">
      <div class="empty-icon">💬</div>
      <h2 class="empty-title">Selecciona una conversación</h2>
      <p class="empty-sub">Los mensajes llegan automáticamente desde WhatsApp, Facebook e Instagram</p>
      <div class="empty-platforms">
        <span class="plat-pill">📘 Facebook</span>
        <span class="plat-pill">📷 Instagram</span>
        <span class="plat-pill">💬 WhatsApp</span>
      </div>
    </div>

    <template v-else>

      <!-- ── Chat Header ──────────────────────────────── -->
      <div class="chat-header">
        <div class="header-left">
          <div class="avatar avatar-lg" :style="{ background: colorAvatar(nombreCliente(convActiva)) }">
            {{ inicialAvatar(nombreCliente(convActiva)) }}
          </div>
          <div class="header-info">
            <p class="client-name">{{ nombreCliente(convActiva) }}</p>
            <div class="header-chips">
              <span :class="['chip', PLATAFORMA[convActiva.plataforma]?.cls ?? '']">
                {{ PLATAFORMA[convActiva.plataforma]?.icon }} {{ PLATAFORMA[convActiva.plataforma]?.label ?? convActiva.plataforma }}
              </span>
              <span v-if="nombreProducto(convActiva.producto_id)" class="chip chip-product">
                📦 {{ nombreProducto(convActiva.producto_id) }}
              </span>
              <span v-if="convActiva.requiere_humano" class="chip chip-urgent">
                ⚠️ Requiere atención
              </span>
            </div>
          </div>
        </div>

        <!-- Mode selector -->
        <div class="mode-selector" role="group" aria-label="Modo de atención">
          <button v-for="m in MODOS" :key="m.key"
            @click="cambiarModo(m.key)"
            :class="['mode-pill', `mode-pill-${m.key}`, modo === m.key ? 'mode-pill-active' : '']"
            :title="m.key === 'bot' ? 'IA responde sola' : m.key === 'asistido' ? 'IA usa tu instrucción' : m.key === 'manual' ? 'Tú respondes directamente' : 'Mensajes guardados, sin respuesta'">
            <span>{{ m.emoji }}</span>
            <span class="mode-label">{{ m.label }}</span>
          </button>
        </div>
      </div>

      <!-- ── Banner: cliente interesado ─────────────── -->
      <Transition name="banner">
        <div v-if="convActiva.requiere_humano && modo !== 'pausado'" class="banner-alert">
          <span class="banner-icon">🔔</span>
          <span>Este cliente quiere comprar — respóndele personalmente</span>
        </div>
      </Transition>

      <!-- ── Banner: bot pausado ─────────────────────── -->
      <Transition name="banner">
        <div v-if="modo === 'pausado'" class="banner-paused">
          <span class="banner-icon">⏸️</span>
          <span>Bot pausado — los mensajes se guardan pero no se responden</span>
        </div>
      </Transition>

      <!-- ── Mensajes ─────────────────────────────────── -->
      <div ref="mensajesRef" class="mensajes-area">
        <TransitionGroup name="msg">
          <template v-for="item in mensajesConFechas" :key="item.id">

            <!-- Separador de fecha -->
            <div v-if="item.tipo === 'separator'" class="date-sep">
              <span class="date-sep-label">{{ formatFechaSep(item.creado_en) }}</span>
            </div>

            <!-- Fila de mensaje -->
            <div v-else :class="['msg-fila', item.tipo === 'cliente' ? 'msg-fila-cliente' : 'msg-fila-bot']">

              <div v-if="item.tipo === 'cliente'"
                class="avatar avatar-xs" :style="{ background: colorAvatar(nombreCliente(convActiva)) }">
                {{ inicialAvatar(nombreCliente(convActiva)) }}
              </div>

              <!-- Carrusel de fotos -->
              <div v-if="item.tipo === 'fotos'" class="burbuja burbuja-bot burbuja-fotos">
                <span class="burbuja-etiqueta" style="color:#c084fc">📷 Fotos del producto</span>
                <div class="carrusel-scroll">
                  <img v-for="(url, fi) in item.imagenes" :key="fi" :src="url"
                    class="carrusel-img" @click="imgActiva = url" />
                </div>
                <span class="burbuja-hora">{{ formatHora(item.creado_en) }}</span>
              </div>

              <!-- Mensajes normales -->
              <div v-else :class="burbujaClase(item.tipo)">
                <span v-if="item.tipo === 'instruccion'" class="burbuja-etiqueta etiqueta-instruccion">
                  📝 Tu instrucción al bot
                </span>
                <span v-if="item.tipo === 'humano'" class="burbuja-etiqueta etiqueta-humano">
                  👤 Tú
                </span>
                <template v-if="item.tipo === 'bot'">
                  <template v-for="(parte, pi) in parsearTexto(item.texto)" :key="pi">
                    <img v-if="parte.tipo === 'imagen'" :src="parte.valor"
                      class="msg-img-inline" @click="imgActiva = parte.valor" />
                    <p v-else-if="parte.valor.trim()" class="burbuja-texto">{{ parte.valor.trim() }}</p>
                  </template>
                </template>
                <p v-else class="burbuja-texto">{{ item.texto }}</p>
                <span class="burbuja-hora">{{ formatHora(item.creado_en) }}</span>
              </div>
            </div>

          </template>
        </TransitionGroup>

        <!-- Typing indicator -->
        <div v-if="respondiendo" class="msg-fila msg-fila-bot" style="padding-top:4px">
          <div class="burbuja burbuja-bot burbuja-typing">
            <span class="dot"></span><span class="dot dot-2"></span><span class="dot dot-3"></span>
          </div>
        </div>
      </div>

      <!-- ── Área de input contextual ─────────────────── -->

      <!-- Bot mode: info bar -->
      <div v-if="modo === 'bot'" class="bot-bar">
        <span class="bot-bar-icon">🤖</span>
        <span>El bot está respondiendo automáticamente</span>
        <button @click="cambiarModo('manual')" class="bot-bar-btn">Tomar control →</button>
      </div>

      <!-- Asistido / Manual / Pausado: input area -->
      <div v-else class="input-area">

        <!-- Context label -->
        <div class="input-context-label">
          <template v-if="modo === 'asistido'">
            <span class="dot-asistido"></span>
            Instrucción para el bot (la IA la usará al responder)
          </template>
          <template v-else-if="modo === 'manual'">
            <span class="dot-manual"></span>
            Responder directamente al cliente
          </template>
          <template v-else-if="modo === 'pausado'">
            <span class="dot-pausado"></span>
            Escribir al cliente (directo o vía IA)
          </template>
        </div>

        <!-- Textarea row -->
        <div class="input-row">
          <textarea
            ref="inputRef"
            v-model="mensajeTexto"
            @input="ajustarTextarea"
            @keydown="handleKeydown"
            :placeholder="modo === 'asistido'
              ? 'Ej: Dile que el precio puede bajar a $800.000...'
              : modo === 'manual'
                ? 'Escribe tu respuesta al cliente...'
                : 'Escribe un mensaje...'"
            rows="1"
            class="chat-textarea"
          ></textarea>
        </div>

        <!-- Action buttons -->
        <div class="input-actions">
          <p class="input-hint">↵ Enter para enviar · Shift+Enter para saltar línea</p>
          <div class="flex gap-2">
            <!-- Manual: solo envío directo -->
            <button v-if="modo === 'manual'"
              @click="enviarMensajeHumano"
              :disabled="!mensajeTexto.trim()"
              class="btn-send btn-send-direct">
              <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5">
                <path stroke-linecap="round" stroke-linejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5"/>
              </svg>
              Enviar
            </button>

            <!-- Asistido: solo instrucción IA -->
            <button v-else-if="modo === 'asistido'"
              @click="enviarInstruccion"
              :disabled="respondiendo || !mensajeTexto.trim()"
              class="btn-send btn-send-ia">
              <span v-if="respondiendo" class="spinner"></span>
              <span v-else>✨</span>
              {{ respondiendo ? 'Procesando...' : 'Instruir IA' }}
            </button>

            <!-- Pausado: ambos botones -->
            <template v-else-if="modo === 'pausado'">
              <button @click="enviarMensajeHumano"
                :disabled="!mensajeTexto.trim()"
                class="btn-send btn-send-direct">
                <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5"/>
                </svg>
                Directo
              </button>
              <button @click="enviarInstruccion"
                :disabled="respondiendo || !mensajeTexto.trim()"
                class="btn-send btn-send-ia">
                <span v-if="respondiendo" class="spinner"></span>
                <span v-else>✨</span>
                {{ respondiendo ? 'Procesando...' : 'Con IA' }}
              </button>
            </template>
          </div>
        </div>
      </div>

    </template>
  </div>

  <!-- ══════════════════════════════════════════════════════
       LIGHTBOX
  ══════════════════════════════════════════════════════ -->
  <Transition name="fade">
    <div v-if="imgActiva" class="lightbox-backdrop" @click.self="imgActiva = null">
      <img :src="imgActiva" class="lightbox-img" @click.stop />
      <button class="lightbox-close" @click="imgActiva = null">
        <svg viewBox="0 0 20 20" fill="currentColor" class="w-4 h-4">
          <path d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z"/>
        </svg>
      </button>
    </div>
  </Transition>

</div>
</template>

<style scoped>
/* ── Layout raíz ──────────────────────────────────────── */
.chat-shell {
  display: flex;
  height: 100vh;
  margin: -2rem;
  overflow: hidden;
  background: #0a0f1e;
}

/* ═══════════════════════════════════════════════════════
   CONV PANEL (left sidebar in chat view)
═══════════════════════════════════════════════════════ */
.conv-panel {
  width: 320px;
  flex-shrink: 0;
  background: #0f1629;
  border-right: 1px solid rgba(255,255,255,0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-header {
  padding: 1rem 1rem 0.875rem;
  border-bottom: 1px solid rgba(255,255,255,0.05);
  background: linear-gradient(135deg, rgba(124,58,237,0.08) 0%, transparent 60%);
  flex-shrink: 0;
}

/* ── Filter tabs ──────────────────────────────────────── */
.filter-row {
  display: flex;
  gap: 0.3rem;
  padding: 0.6rem 0.75rem 0.45rem;
  overflow-x: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(168,85,247,0.3) transparent;
  border-bottom: 1px solid rgba(255,255,255,0.04);
  flex-shrink: 0;
}
.filter-row::-webkit-scrollbar { height: 3px; }
.filter-row::-webkit-scrollbar-track { background: transparent; }
.filter-row::-webkit-scrollbar-thumb { background: rgba(168,85,247,0.3); border-radius: 2px; }
.filter-tab {
  white-space: nowrap;
  padding: 0.28rem 0.7rem;
  border-radius: 9999px;
  font-size: 0.72rem;
  font-weight: 600;
  color: #64748b;
  background: transparent;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all .15s;
}
.filter-tab:hover { color: #94a3b8; background: rgba(255,255,255,0.04); }
.filter-tab-active {
  color: #c084fc;
  background: rgba(124,58,237,0.15);
  border-color: rgba(124,58,237,0.3);
}

/* ── Search ───────────────────────────────────────────── */
.search-wrap {
  position: relative;
  margin: 0.5rem 0.75rem 0.4rem;
  border-radius: 12px;
  border: 1px solid rgba(255,255,255,0.07);
  background: rgba(255,255,255,0.03);
  transition: border-color .2s, box-shadow .2s;
  flex-shrink: 0;
}
.search-wrap.focused {
  border-color: rgba(124,58,237,0.5);
  box-shadow: 0 0 0 3px rgba(124,58,237,0.1);
}
.search-icon {
  position: absolute; left: 0.625rem; top: 50%;
  transform: translateY(-50%);
  width: 14px; height: 14px; color: #475569;
  pointer-events: none;
}
.search-input {
  width: 100%;
  background: transparent;
  color: white;
  border: none;
  padding: 0.5rem 2rem 0.5rem 2.1rem;
  font-size: 0.8rem;
  outline: none;
}
.search-input::placeholder { color: #475569; }
.search-clear {
  position: absolute; right: 0.5rem; top: 50%;
  transform: translateY(-50%);
  color: #475569; font-size: 0.7rem;
  background: none; border: none; cursor: pointer;
  transition: color .15s;
}
.search-clear:hover { color: #94a3b8; }

/* ── Conv list ────────────────────────────────────────── */
.conv-list {
  flex: 1;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #1e293b transparent;
  padding: 0.375rem 0;
}

/* Loading skeleton */
.conv-skeleton {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.75rem 1rem;
}
.skel-avatar {
  width: 40px; height: 40px; border-radius: 50%;
  background: linear-gradient(90deg, #1e293b 25%, #263347 50%, #1e293b 75%);
  background-size: 200% 100%;
  animation: shimmer 1.4s ease infinite;
  flex-shrink: 0;
}
.skel-lines { flex: 1; display: flex; flex-direction: column; gap: 6px; }
.skel-line {
  border-radius: 6px;
  background: linear-gradient(90deg, #1e293b 25%, #263347 50%, #1e293b 75%);
  background-size: 200% 100%;
  animation: shimmer 1.4s ease infinite;
}
.skel-name    { height: 10px; width: 55%; }
.skel-preview { height: 9px;  width: 80%; }

/* Empty state in list */
.conv-empty {
  display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  padding: 3rem 1rem;
  text-align: center;
}

/* Conv item */
.conv-item {
  display: flex; align-items: center; gap: 0.75rem;
  padding: 0.7rem 1rem;
  cursor: pointer;
  border-left: 3px solid transparent;
  transition: background .15s, border-color .15s;
  position: relative;
}
.conv-item:hover { background: rgba(255,255,255,0.03); }
.conv-activa {
  background: rgba(124,58,237,0.08) !important;
  border-left-color: #7c3aed !important;
}
.conv-body { flex: 1; min-width: 0; }
.conv-row1 { display: flex; align-items: baseline; justify-content: space-between; gap: 4px; margin-bottom: 2px; }
.conv-nombre {
  color: white; font-weight: 600; font-size: 0.8rem;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0;
}
.conv-hora   { color: #4b5563; font-size: 0.65rem; flex-shrink: 0; }
.conv-preview {
  color: #64748b; font-size: 0.74rem;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.urgency-dot {
  width: 9px; height: 9px; border-radius: 50%;
  background: #f97316;
  flex-shrink: 0;
  animation: pulse-orange 2s ease infinite;
}

/* Platform badge on avatar */
.plat-badge {
  position: absolute; bottom: -2px; right: -2px;
  font-size: 0.65rem; line-height: 1;
  background: #0f1629;
  border-radius: 50%;
  padding: 1px;
  border: 1px solid rgba(255,255,255,0.08);
}

/* ═══════════════════════════════════════════════════════
   AVATAR
═══════════════════════════════════════════════════════ */
.avatar {
  width: 40px; height: 40px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  color: white; font-weight: 700; font-size: 0.95rem;
  flex-shrink: 0;
  position: relative;
}
.avatar-lg { width: 42px; height: 42px; font-size: 1rem; }
.avatar-xs { width: 26px; height: 26px; font-size: 0.7rem; }

/* ═══════════════════════════════════════════════════════
   CHAT AREA
═══════════════════════════════════════════════════════ */
.chat-area {
  flex: 1; display: flex; flex-direction: column;
  background: #0a0f1e;
  overflow: hidden;
}

/* ── Empty state ──────────────────────────────────────── */
.empty-state {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  text-align: center; padding: 2rem;
  background: radial-gradient(circle at 50% 40%, rgba(124,58,237,0.05) 0%, transparent 70%);
}
.empty-icon {
  font-size: 4rem; margin-bottom: 1.25rem;
  filter: drop-shadow(0 0 24px rgba(168,85,247,0.3));
  animation: float 3s ease-in-out infinite;
}
.empty-title { color: white; font-weight: 700; font-size: 1.15rem; }
.empty-sub   { color: #475569; font-size: 0.875rem; margin-top: 0.5rem; max-width: 340px; line-height: 1.6; }
.empty-platforms {
  display: flex; gap: 0.5rem; margin-top: 1.5rem; flex-wrap: wrap; justify-content: center;
}
.plat-pill {
  padding: 0.3rem 0.75rem;
  border-radius: 9999px;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  color: #94a3b8;
  font-size: 0.75rem;
}

/* ── Chat Header ──────────────────────────────────────── */
.chat-header {
  display: flex; align-items: center; gap: 1rem;
  padding: 0.875rem 1.25rem;
  background: rgba(15,22,41,0.9);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(255,255,255,0.06);
  flex-shrink: 0;
  flex-wrap: wrap; gap: 0.75rem;
}
.header-left { display: flex; align-items: center; gap: 0.75rem; flex: 1; min-width: 0; }
.header-info { flex: 1; min-width: 0; }
.client-name { color: white; font-weight: 700; font-size: 0.95rem; line-height: 1.3; }
.header-chips { display: flex; align-items: center; gap: 0.4rem; margin-top: 3px; flex-wrap: wrap; }
.chip {
  display: inline-flex; align-items: center; gap: 3px;
  padding: 0.18rem 0.55rem; border-radius: 9999px;
  font-size: 0.68rem; font-weight: 600; border: 1px solid;
}
.chip-fb      { background: rgba(24,119,242,0.12); color: #60a5fa; border-color: rgba(24,119,242,0.25); }
.chip-ig      { background: rgba(225,48,108,0.12); color: #f472b6; border-color: rgba(225,48,108,0.25); }
.chip-wa      { background: rgba(37,211,102,0.12); color: #4ade80; border-color: rgba(37,211,102,0.25); }
.chip-product { background: rgba(168,85,247,0.1);  color: #c084fc; border-color: rgba(168,85,247,0.2); }
.chip-urgent  { background: rgba(251,191,36,0.1);  color: #fbbf24; border-color: rgba(251,191,36,0.25); animation: pulse-badge 2s ease infinite; }

/* ── Mode selector ────────────────────────────────────── */
.mode-selector {
  display: flex; gap: 0.25rem;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 12px;
  padding: 3px;
  flex-shrink: 0;
}
.mode-pill {
  display: flex; align-items: center; gap: 4px;
  padding: 0.3rem 0.65rem;
  border-radius: 9px;
  font-size: 0.73rem; font-weight: 600;
  color: #64748b;
  background: transparent;
  border: none; cursor: pointer;
  transition: all .18s;
}
.mode-pill:hover:not(.mode-pill-active) { color: #94a3b8; background: rgba(255,255,255,0.05); }
.mode-label { display: none; }
@media (min-width: 1100px) { .mode-label { display: inline; } }

.mode-pill-active.mode-pill-bot      { background: rgba(124,58,237,0.25); color: #c084fc; }
.mode-pill-active.mode-pill-asistido { background: rgba(37,99,235,0.25);  color: #93c5fd; }
.mode-pill-active.mode-pill-manual   { background: rgba(5,150,105,0.25);  color: #6ee7b7; }
.mode-pill-active.mode-pill-pausado  { background: rgba(100,116,139,0.25);color: #94a3b8; }

/* ── Banners ──────────────────────────────────────────── */
.banner-alert, .banner-paused {
  display: flex; align-items: center; gap: 0.6rem;
  padding: 0.55rem 1.25rem;
  font-size: 0.8rem; font-weight: 600;
  flex-shrink: 0;
}
.banner-alert  {
  background: rgba(234,179,8,0.08);
  border-bottom: 1px solid rgba(234,179,8,0.15);
  color: #fbbf24;
}
.banner-paused {
  background: rgba(100,116,139,0.1);
  border-bottom: 1px solid rgba(100,116,139,0.18);
  color: #94a3b8;
}
.banner-icon { font-size: 1rem; flex-shrink: 0; }

/* ── Mensajes area ────────────────────────────────────── */
.mensajes-area {
  flex: 1; overflow-y: auto;
  padding: 1.25rem;
  display: flex; flex-direction: column; gap: 0.6rem;
  scrollbar-width: thin;
  scrollbar-color: #1e293b transparent;
}

/* Date separator */
.date-sep {
  display: flex; align-items: center;
  gap: 0.75rem; margin: 0.5rem 0;
}
.date-sep::before, .date-sep::after {
  content: ''; flex: 1;
  height: 1px; background: rgba(255,255,255,0.06);
}
.date-sep-label {
  color: #475569; font-size: 0.7rem; font-weight: 600;
  letter-spacing: 0.04em;
  background: rgba(10,15,30,0.9);
  padding: 0.15rem 0.65rem;
  border-radius: 9999px;
  border: 1px solid rgba(255,255,255,0.05);
  white-space: nowrap;
}

/* Message rows */
.msg-fila { display: flex; align-items: flex-end; gap: 0.45rem; }
.msg-fila-cliente { justify-content: flex-start; }
.msg-fila-bot     { justify-content: flex-end; }

/* Bubbles */
.burbuja {
  max-width: min(72%, 520px);
  border-radius: 18px;
  padding: 0.55rem 0.9rem;
}
.burbuja-cliente {
  background: #1e2d45;
  border: 1px solid rgba(255,255,255,0.06);
  border-bottom-left-radius: 4px;
}
.burbuja-bot {
  background: linear-gradient(135deg, #6d28d9, #7c3aed);
  border-bottom-right-radius: 4px;
  box-shadow: 0 4px 14px rgba(109,40,217,0.3);
}
.burbuja-instruccion {
  background: rgba(120,80,0,0.45);
  border: 1px solid rgba(161,98,7,0.4);
  border-bottom-right-radius: 4px;
}
.burbuja-humano {
  background: linear-gradient(135deg, #1e40af, #1d4ed8);
  border-bottom-right-radius: 4px;
  box-shadow: 0 4px 14px rgba(29,78,216,0.25);
}
.burbuja-etiqueta {
  display: block; font-size: 0.64rem; font-weight: 700;
  letter-spacing: 0.03em; margin-bottom: 3px;
}
.etiqueta-instruccion { color: #fcd34d; }
.etiqueta-humano      { color: #bfdbfe; }
.burbuja-texto {
  color: white; font-size: 0.855rem;
  line-height: 1.55; white-space: pre-line; word-break: break-word;
}
.burbuja-hora {
  display: block; font-size: 0.62rem;
  margin-top: 3px; color: rgba(255,255,255,0.38);
  text-align: right;
}

/* Typing indicator */
.burbuja-typing { display: flex; align-items: center; gap: 5px; padding: 0.65rem 0.9rem; }
.dot { width: 7px; height: 7px; border-radius: 50%; background: rgba(255,255,255,0.65); animation: bounce-dot 1.2s ease infinite; }
.dot-2 { animation-delay: 0.18s; }
.dot-3 { animation-delay: 0.36s; }

/* Fotos */
.burbuja-fotos { max-width: min(85%, 560px); padding: 0.6rem 0.75rem 0.5rem; }
.carrusel-scroll {
  display: flex; gap: 0.5rem;
  overflow-x: auto; padding: 0.4rem 0 0.3rem;
  scrollbar-width: thin; scrollbar-color: #4c1d95 transparent;
}
.carrusel-img {
  height: 130px; width: auto; min-width: 100px;
  border-radius: 10px; object-fit: cover;
  cursor: pointer; flex-shrink: 0;
  transition: transform .15s; border: 2px solid transparent;
}
.carrusel-img:hover { transform: scale(1.03); border-color: rgba(192,132,252,0.7); }
.msg-img-inline {
  display: block; max-width: 100%; max-height: 220px;
  border-radius: 10px; object-fit: cover;
  margin: 4px 0; cursor: pointer; transition: opacity .15s;
}
.msg-img-inline:hover { opacity: 0.88; }

/* ── Bot bar ──────────────────────────────────────────── */
.bot-bar {
  display: flex; align-items: center; gap: 0.6rem;
  padding: 0.7rem 1.25rem;
  background: rgba(109,40,217,0.08);
  border-top: 1px solid rgba(109,40,217,0.15);
  color: #a78bfa; font-size: 0.8rem; font-weight: 500;
  flex-shrink: 0;
}
.bot-bar-icon { font-size: 1rem; }
.bot-bar-btn {
  margin-left: auto; font-size: 0.75rem; font-weight: 700;
  color: #c084fc; background: rgba(124,58,237,0.15);
  border: 1px solid rgba(124,58,237,0.3);
  border-radius: 9px; padding: 0.28rem 0.75rem;
  cursor: pointer; transition: all .15s;
}
.bot-bar-btn:hover { background: rgba(124,58,237,0.28); color: #e9d5ff; }

/* ── Input area ───────────────────────────────────────── */
.input-area {
  padding: 0.75rem 1.25rem 1rem;
  border-top: 1px solid rgba(255,255,255,0.06);
  background: rgba(10,15,30,0.8);
  backdrop-filter: blur(8px);
  flex-shrink: 0;
  display: flex; flex-direction: column; gap: 0.5rem;
}
.input-context-label {
  display: flex; align-items: center; gap: 0.4rem;
  font-size: 0.7rem; font-weight: 600; color: #475569;
  letter-spacing: 0.02em;
}
.dot-asistido { width: 6px; height: 6px; border-radius: 50%; background: #60a5fa; flex-shrink: 0; }
.dot-manual   { width: 6px; height: 6px; border-radius: 50%; background: #4ade80; flex-shrink: 0; }
.dot-pausado  { width: 6px; height: 6px; border-radius: 50%; background: #94a3b8; flex-shrink: 0; }

.input-row {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 14px;
  transition: border-color .2s, box-shadow .2s;
}
.input-row:focus-within {
  border-color: rgba(124,58,237,0.45);
  box-shadow: 0 0 0 3px rgba(124,58,237,0.08);
}
.chat-textarea {
  width: 100%; background: transparent;
  color: white; border: none; border-radius: 14px;
  padding: 0.65rem 1rem; font-size: 0.875rem; line-height: 1.5;
  outline: none; resize: none; max-height: 140px; overflow-y: auto;
  box-sizing: border-box;
  scrollbar-width: thin; scrollbar-color: #334155 transparent;
}
.chat-textarea::placeholder { color: #475569; }

.input-actions {
  display: flex; align-items: center; justify-content: space-between;
}
.input-hint { color: #374151; font-size: 0.67rem; }

.btn-send {
  display: flex; align-items: center; gap: 0.4rem;
  padding: 0.45rem 1rem;
  border-radius: 10px; border: none;
  font-size: 0.8rem; font-weight: 700;
  cursor: pointer; transition: all .15s; color: white;
}
.btn-send:disabled { opacity: 0.4; cursor: not-allowed; }
.btn-send-direct {
  background: linear-gradient(135deg, #1e40af, #2563eb);
  box-shadow: 0 3px 10px rgba(37,99,235,0.25);
}
.btn-send-direct:hover:not(:disabled) { background: linear-gradient(135deg, #1e3a8a, #1d4ed8); transform: translateY(-1px); }
.btn-send-ia {
  background: linear-gradient(135deg, #6d28d9, #7c3aed);
  box-shadow: 0 3px 10px rgba(109,40,217,0.3);
}
.btn-send-ia:hover:not(:disabled) { background: linear-gradient(135deg, #5b21b6, #6d28d9); transform: translateY(-1px); }
.spinner {
  width: 13px; height: 13px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}

/* ── Lightbox ─────────────────────────────────────────── */
.lightbox-backdrop {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.88);
  backdrop-filter: blur(10px);
  display: flex; align-items: center; justify-content: center;
  z-index: 100; padding: 1.5rem;
}
.lightbox-img {
  max-width: 90vw; max-height: 85vh;
  border-radius: 14px; object-fit: contain;
  box-shadow: 0 40px 100px rgba(0,0,0,0.7);
}
.lightbox-close {
  position: fixed; top: 1.25rem; right: 1.5rem;
  background: rgba(255,255,255,0.1);
  border: 1px solid rgba(255,255,255,0.15);
  color: white; width: 38px; height: 38px;
  border-radius: 50%; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: background .15s;
}
.lightbox-close:hover { background: rgba(255,255,255,0.2); }

/* ═══════════════════════════════════════════════════════
   ANIMACIONES
═══════════════════════════════════════════════════════ */
@keyframes shimmer {
  0%   { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
@keyframes bounce-dot {
  0%, 80%, 100% { transform: translateY(0); }
  40%           { transform: translateY(-7px); }
}
@keyframes pulse-orange {
  0%, 100% { box-shadow: 0 0 0 0 rgba(249,115,22,0.5); }
  50%       { box-shadow: 0 0 0 5px rgba(249,115,22,0); }
}
@keyframes pulse-badge {
  0%, 100% { box-shadow: 0 0 0 0 rgba(251,191,36,0.4); }
  50%       { box-shadow: 0 0 0 4px rgba(251,191,36,0); }
}
@keyframes float {
  0%, 100% { transform: translateY(0); }
  50%       { transform: translateY(-8px); }
}
@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Transition: mensaje */
.msg-enter-active { transition: opacity .22s ease, transform .22s ease; }
.msg-enter-from   { opacity: 0; transform: translateY(12px); }

/* Transition: banner */
.banner-enter-active, .banner-leave-active { transition: all .25s ease; }
.banner-enter-from, .banner-leave-to       { opacity: 0; transform: translateY(-8px); }

/* Transition: badge count */
.badge-pop-enter-active { transition: all .3s cubic-bezier(0.34,1.56,0.64,1); }
.badge-pop-enter-from   { opacity: 0; transform: scale(0.4); }

/* Transition: conv list items */
.conv-item-anim-enter-active { transition: opacity .2s ease, transform .2s ease; }
.conv-item-anim-enter-from   { opacity: 0; transform: translateX(-10px); }

/* Transition: lightbox */
.fade-enter-active, .fade-leave-active { transition: opacity .2s ease; }
.fade-enter-from, .fade-leave-to       { opacity: 0; }

/* Badge count */
.badge-count {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 20px; height: 20px; padding: 0 5px;
  border-radius: 9999px;
  background: linear-gradient(135deg, #f97316, #ef4444);
  color: white; font-size: 0.68rem; font-weight: 800;
  box-shadow: 0 2px 8px rgba(249,115,22,0.4);
}
</style>
