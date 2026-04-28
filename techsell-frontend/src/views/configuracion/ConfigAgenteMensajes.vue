<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useAgenteMensajesStore } from '../../stores/agenteMensajes'

const store = useAgenteMensajesStore()

// ── Local state ───────────────────────────────────────────────────────────────
const fbActivo          = ref(false)
const igActivo          = ref(false)
const autoActivo        = ref(false)
const intervaloMinutos  = ref(30)

const igCookieInput     = ref('')
const igPerfilInput     = ref('')
const guardandoIg       = ref(false)
const igError           = ref('')
const igExito           = ref(false)
const confirmarBorrarIg = ref(false)

const fbPinInput         = ref('')
const guardandoPin       = ref(false)
const pinExito           = ref(false)
const pinError           = ref('')
const confirmarBorrarPin = ref(false)

const guardandoConfig   = ref(false)
const configExito       = ref(false)
const configError       = ref('')
const sincResultado     = ref(null)
const inputValor        = ref('')
const enviandoInput     = ref(false)

// Activity log dropdown + tabs
const logsAbiertos  = ref(false)
const tabActiva     = ref('hoy')   // 'hoy' | 'historial'

let exitoTimer = null

// ── Computed ──────────────────────────────────────────────────────────────────
const puedeGuardar = computed(() => !store.guardando && !store.sincronizando)

const puedeEjecutarAmbas = computed(() =>
  !store.sincronizando && (fbActivo.value || igActivo.value)
)
const puedeEjecutarFb = computed(() =>
  !store.sincronizando && store.config?.fb_disponible
)
const puedeEjecutarIg = computed(() =>
  !store.sincronizando && store.config?.ig_conectado
)

const logsVisibles = computed(() =>
  tabActiva.value === 'hoy' ? store.logsHoy : store.logs
)

// ── Lifecycle ─────────────────────────────────────────────────────────────────
onMounted(async () => {
  await store.fetchConfig()
  await store.fetchLogs()
  _poblarFormulario()
})
onUnmounted(() => { if (exitoTimer) clearTimeout(exitoTimer) })

function _poblarFormulario() {
  if (!store.config) return
  fbActivo.value         = store.config.fb_activo         ?? false
  igActivo.value         = store.config.ig_activo         ?? false
  autoActivo.value       = store.config.activo            ?? false
  intervaloMinutos.value = store.config.intervalo_minutos ?? 30
}

// ── Handlers ──────────────────────────────────────────────────────────────────
async function guardarConfig() {
  configError.value = ''
  configExito.value = false
  guardandoConfig.value = true
  try {
    await store.guardarConfig({
      fb_activo:         fbActivo.value,
      ig_activo:         igActivo.value,
      activo:            autoActivo.value,
      intervalo_minutos: intervaloMinutos.value,
    })
    configExito.value = true
    exitoTimer = setTimeout(() => { configExito.value = false }, 4000)
  } catch (e) {
    configError.value = e.response?.data?.detail || 'Error al guardar'
  } finally {
    guardandoConfig.value = false
  }
}

async function guardarIgCookies() {
  igError.value = ''
  igExito.value = false
  guardandoIg.value = true
  try {
    await store.guardarIgCookies(igCookieInput.value.trim(), igPerfilInput.value.trim())
    igCookieInput.value = ''
    igPerfilInput.value = ''
    igExito.value = true
    exitoTimer = setTimeout(() => { igExito.value = false }, 4000)
  } catch (e) {
    igError.value = e.response?.data?.detail || 'Error al guardar cookies'
  } finally {
    guardandoIg.value = false
  }
}

async function guardarFbPin() {
  pinError.value = ''
  pinExito.value = false
  if (!fbPinInput.value.trim()) return
  guardandoPin.value = true
  try {
    await store.guardarFbPin(fbPinInput.value.trim())
    fbPinInput.value = ''
    pinExito.value = true
    exitoTimer = setTimeout(() => { pinExito.value = false }, 4000)
  } catch (e) {
    pinError.value = e.response?.data?.detail || 'Error al guardar el PIN'
  } finally {
    guardandoPin.value = false
  }
}

async function eliminarFbPin() {
  if (!confirmarBorrarPin.value) { confirmarBorrarPin.value = true; return }
  confirmarBorrarPin.value = false
  await store.eliminarFbPin()
}

async function eliminarIgCookies() {
  if (!confirmarBorrarIg.value) { confirmarBorrarIg.value = true; return }
  confirmarBorrarIg.value = false
  await store.eliminarIgCookies()
}

async function enviarInput() {
  if (!inputValor.value.trim() || !store.inputPendiente) return
  enviandoInput.value = true
  try {
    await store.responderInput(store.inputPendiente.jobId, inputValor.value.trim())
    inputValor.value = ''
  } finally {
    enviandoInput.value = false
  }
}

async function ejecutar(plataforma = null) {
  sincResultado.value = null
  try {
    const res = await store.sincronizar(plataforma)
    sincResultado.value = { ok: true, mensaje: res.mensaje || 'Sincronización completada' }
  } catch (e) {
    sincResultado.value = { ok: false, mensaje: e.message || 'Error durante la sincronización' }
  }
}

function formatFecha(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('es-CO', {
    month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

function duracion(log) {
  if (!log.iniciado_en || !log.finalizado_en) return null
  const ms = new Date(log.finalizado_en) - new Date(log.iniciado_en)
  if (ms < 60000) return `${Math.round(ms / 1000)}s`
  return `${Math.round(ms / 60000)}m`
}
</script>

<template>
  <div class="max-w-2xl mx-auto space-y-5">

    <!-- Header -->
    <div>
      <h1 class="text-2xl font-bold text-white flex items-center gap-2">
        <span class="text-2xl">🤖</span> Agente de Mensajes
      </h1>
      <p class="text-gray-400 text-sm mt-0.5">
        Responde automáticamente mensajes de Messenger e Instagram DMs usando IA,
        sin necesidad de la API de Meta.
      </p>
    </div>

    <!-- ── Conexiones (2 columnas) ─────────────────────────────────────────── -->
    <div class="grid grid-cols-2 gap-3">

      <!-- Facebook -->
      <div class="bg-gray-800 border rounded-2xl p-4"
        :class="store.config?.fb_disponible ? 'border-blue-500/30' : 'border-gray-700'">
        <div class="flex items-center gap-3 mb-3">
          <div class="w-9 h-9 rounded-full flex items-center justify-center shrink-0 text-xl"
            :class="store.config?.fb_disponible ? 'bg-blue-600/20' : 'bg-gray-700'">
            🔵
          </div>
          <div class="min-w-0">
            <p class="text-white font-semibold text-sm">Facebook</p>
            <p v-if="store.config?.fb_disponible" class="text-green-400 text-xs">
              ✅ Listo
            </p>
            <p v-else class="text-yellow-400 text-xs">Sin cookies</p>
          </div>
        </div>

        <div v-if="!store.config?.fb_disponible" class="text-xs text-gray-400">
          Ve a
          <router-link to="/configuracion/marketplace" class="underline text-blue-400">
            Configuración → Marketplace
          </router-link>
          para conectar Facebook.
        </div>

        <!-- PIN E2E -->
        <div v-if="store.config?.fb_disponible" class="mt-2 pt-2 border-t border-gray-700">
          <div class="flex items-center justify-between mb-1">
            <p class="text-xs text-gray-400">PIN cifrado E2E</p>
            <span v-if="store.config?.fb_pin_guardado" class="text-xs text-green-400">✅ guardado</span>
          </div>

          <div v-if="store.config?.fb_pin_guardado" class="flex items-center gap-2">
            <span v-if="confirmarBorrarPin" class="text-xs text-red-300">¿Confirmar?</span>
            <button @click="eliminarFbPin"
              :class="confirmarBorrarPin ? 'bg-red-600 hover:bg-red-700 text-white' : 'bg-gray-700 hover:bg-gray-600 text-gray-300'"
              class="text-xs px-2.5 py-1 rounded-lg transition-colors">
              {{ confirmarBorrarPin ? 'Sí, borrar' : 'Borrar PIN' }}
            </button>
          </div>

          <div v-else class="flex gap-2">
            <input v-model="fbPinInput" type="password" inputmode="numeric"
              placeholder="PIN numérico"
              class="flex-1 min-w-0 bg-gray-900 border border-gray-700 rounded-lg px-2 py-1 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 tracking-widest" />
            <button @click="guardarFbPin" :disabled="!fbPinInput.trim() || guardandoPin"
              class="bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white text-xs px-2.5 py-1 rounded-lg transition-colors shrink-0">
              {{ guardandoPin ? '...' : 'Guardar' }}
            </button>
          </div>
          <div v-if="pinError" class="text-red-400 text-xs mt-1">{{ pinError }}</div>
          <div v-if="pinExito" class="text-green-400 text-xs mt-1">✅ PIN guardado</div>
        </div>
      </div>

      <!-- Instagram -->
      <div class="bg-gray-800 border rounded-2xl p-4"
        :class="store.config?.ig_conectado ? 'border-pink-500/30' : 'border-gray-700'">
        <div class="flex items-center gap-3 mb-3">
          <div class="w-9 h-9 rounded-full flex items-center justify-center shrink-0 text-xl"
            :class="store.config?.ig_conectado ? 'bg-pink-600/20' : 'bg-gray-700'">
            {{ store.config?.ig_conectado ? '🟣' : '📷' }}
          </div>
          <div class="min-w-0 flex-1">
            <p class="text-white font-semibold text-sm">Instagram</p>
            <p v-if="store.config?.ig_conectado" class="text-green-400 text-xs truncate">
              ✅ {{ store.config.ig_perfil_nombre ? `@${store.config.ig_perfil_nombre}` : 'Conectado' }}
            </p>
            <p v-else class="text-gray-400 text-xs">No conectado</p>
          </div>
          <button v-if="store.config?.ig_conectado" @click="eliminarIgCookies"
            :class="confirmarBorrarIg ? 'bg-red-600 hover:bg-red-700 text-white' : 'bg-gray-700 hover:bg-gray-600 text-gray-300'"
            class="text-xs px-2 py-1 rounded-lg transition-colors shrink-0">
            {{ confirmarBorrarIg ? '¿Sí?' : '✕' }}
          </button>
        </div>

        <!-- IG Cookie form -->
        <div v-if="!store.config?.ig_conectado" class="space-y-2">
          <input v-model="igPerfilInput" type="text" placeholder="@usuario (opcional)"
            class="w-full bg-gray-900 border border-gray-700 rounded-lg px-2 py-1 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-pink-500" />
          <textarea v-model="igCookieInput" rows="2"
            placeholder='[{"name":"sessionid","value":"..."}]'
            class="w-full bg-gray-900 border border-gray-700 rounded-lg px-2 py-1 text-xs text-white placeholder-gray-500 focus:outline-none focus:border-pink-500 font-mono resize-none"></textarea>
          <div v-if="igError" class="text-red-400 text-xs">{{ igError }}</div>
          <div v-if="igExito" class="text-green-400 text-xs">✅ Cookies guardadas</div>
          <button @click="guardarIgCookies" :disabled="!igCookieInput.trim() || guardandoIg"
            class="w-full bg-pink-600 hover:bg-pink-700 disabled:opacity-40 text-white text-xs font-semibold py-1.5 rounded-lg transition-colors">
            {{ guardandoIg ? 'Guardando...' : 'Guardar cookies' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ── Configuración ───────────────────────────────────────────────────── -->
    <div class="bg-gray-800 border border-gray-700 rounded-2xl p-5 space-y-4">
      <p class="text-white font-semibold text-sm">Configuración del agente</p>

      <!-- Plataformas activas -->
      <div class="space-y-3">
        <label class="flex items-center justify-between cursor-pointer">
          <div>
            <p class="text-sm text-white">Facebook Messenger</p>
            <p class="text-xs text-gray-400">
              {{ store.config?.fb_disponible ? 'Usa las cookies del Marketplace' : 'Requiere cookies de Facebook' }}
            </p>
          </div>
          <div @click="fbActivo = !fbActivo && !!store.config?.fb_disponible"
            :class="fbActivo && store.config?.fb_disponible ? 'bg-blue-600' : 'bg-gray-600'"
            class="w-11 h-6 rounded-full transition-colors cursor-pointer relative"
            :style="!store.config?.fb_disponible ? 'opacity:0.4;cursor:not-allowed' : ''">
            <div :class="fbActivo && store.config?.fb_disponible ? 'translate-x-5' : 'translate-x-0.5'"
              class="absolute top-0.5 w-5 h-5 bg-white rounded-full transition-transform shadow"></div>
          </div>
        </label>

        <label class="flex items-center justify-between cursor-pointer">
          <div>
            <p class="text-sm text-white">Instagram DMs</p>
            <p class="text-xs text-gray-400">
              {{ store.config?.ig_conectado ? 'Conectado' : 'Requiere cookies de Instagram' }}
            </p>
          </div>
          <div @click="igActivo = !igActivo && !!store.config?.ig_conectado"
            :class="igActivo && store.config?.ig_conectado ? 'bg-pink-600' : 'bg-gray-600'"
            class="w-11 h-6 rounded-full transition-colors cursor-pointer relative"
            :style="!store.config?.ig_conectado ? 'opacity:0.4;cursor:not-allowed' : ''">
            <div :class="igActivo && store.config?.ig_conectado ? 'translate-x-5' : 'translate-x-0.5'"
              class="absolute top-0.5 w-5 h-5 bg-white rounded-full transition-transform shadow"></div>
          </div>
        </label>
      </div>

      <!-- Intervalo -->
      <div>
        <label class="text-xs text-gray-400 mb-1.5 block">
          Intervalo de revisión automática
        </label>
        <div class="flex items-center gap-3">
          <input v-model.number="intervaloMinutos" type="range" min="1" max="120" step="1"
            class="flex-1 accent-purple-500" />
          <span class="text-white text-sm font-mono w-12 text-right">{{ intervaloMinutos }}m</span>
        </div>
      </div>

      <!-- Auto-sync -->
      <label class="flex items-center justify-between cursor-pointer">
        <div>
          <p class="text-sm text-white">Sincronización automática</p>
          <p class="text-xs text-gray-400">Revisa y responde cada {{ intervaloMinutos }} minutos</p>
        </div>
        <div @click="autoActivo = !autoActivo"
          :class="autoActivo ? 'bg-purple-600' : 'bg-gray-600'"
          class="w-11 h-6 rounded-full transition-colors cursor-pointer relative">
          <div :class="autoActivo ? 'translate-x-5' : 'translate-x-0.5'"
            class="absolute top-0.5 w-5 h-5 bg-white rounded-full transition-transform shadow"></div>
        </div>
      </label>

      <div v-if="configError" class="text-red-400 text-xs">{{ configError }}</div>
      <div v-if="configExito" class="text-green-400 text-xs">✅ Configuración guardada</div>

      <button @click="guardarConfig" :disabled="!puedeGuardar"
        class="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-40 text-white text-sm font-semibold py-2.5 rounded-xl transition-colors">
        {{ guardandoConfig ? 'Guardando...' : 'Guardar configuración' }}
      </button>
    </div>

    <!-- ── Ejecutar ────────────────────────────────────────────────────────── -->
    <div class="bg-gray-800 border border-gray-700 rounded-2xl p-5 space-y-4">
      <div class="flex items-center justify-between">
        <p class="text-white font-semibold text-sm">Ejecutar agente</p>
        <p class="text-xs text-gray-500">Escanea el inbox y responde mensajes pendientes</p>
      </div>

      <!-- Botones de ejecución -->
      <div class="grid grid-cols-3 gap-2">
        <!-- Ambas -->
        <button @click="ejecutar(null)" :disabled="!puedeEjecutarAmbas"
          class="flex flex-col items-center gap-1.5 py-3 rounded-xl border transition-all text-sm font-semibold disabled:opacity-40"
          :class="store.plataformaActiva === 'ambas' && store.sincronizando
            ? 'bg-purple-600/20 border-purple-500 text-purple-300'
            : 'bg-gray-700 hover:bg-gray-600 border-gray-600 text-white'">
          <span v-if="store.plataformaActiva === 'ambas' && store.sincronizando"
            class="w-5 h-5 border-2 border-purple-400 border-t-transparent rounded-full animate-spin"></span>
          <span v-else class="text-lg">🔄</span>
          <span class="text-xs">Ambas</span>
        </button>

        <!-- Solo Facebook -->
        <button @click="ejecutar('fb')" :disabled="!puedeEjecutarFb"
          class="flex flex-col items-center gap-1.5 py-3 rounded-xl border transition-all text-sm font-semibold disabled:opacity-40"
          :class="store.plataformaActiva === 'fb' && store.sincronizando
            ? 'bg-blue-600/20 border-blue-500 text-blue-300'
            : 'bg-gray-700 hover:bg-gray-600 border-gray-600 text-white'">
          <span v-if="store.plataformaActiva === 'fb' && store.sincronizando"
            class="w-5 h-5 border-2 border-blue-400 border-t-transparent rounded-full animate-spin"></span>
          <span v-else class="text-lg">🔵</span>
          <span class="text-xs">Facebook</span>
        </button>

        <!-- Solo Instagram -->
        <button @click="ejecutar('ig')" :disabled="!puedeEjecutarIg"
          class="flex flex-col items-center gap-1.5 py-3 rounded-xl border transition-all text-sm font-semibold disabled:opacity-40"
          :class="store.plataformaActiva === 'ig' && store.sincronizando
            ? 'bg-pink-600/20 border-pink-500 text-pink-300'
            : 'bg-gray-700 hover:bg-gray-600 border-gray-600 text-white'">
          <span v-if="store.plataformaActiva === 'ig' && store.sincronizando"
            class="w-5 h-5 border-2 border-pink-400 border-t-transparent rounded-full animate-spin"></span>
          <span v-else class="text-lg">🟣</span>
          <span class="text-xs">Instagram</span>
        </button>
      </div>

      <!-- Progreso -->
      <div v-if="store.sincronizando && !store.inputPendiente"
        class="flex items-center gap-3 bg-purple-900/20 border border-purple-500/20 rounded-xl p-3">
        <div class="w-4 h-4 border-2 border-purple-400 border-t-transparent rounded-full animate-spin shrink-0"></div>
        <p class="text-purple-300 text-sm">Escaneando conversaciones y generando respuestas…</p>
      </div>

      <!-- Human-in-the-loop -->
      <div v-if="store.inputPendiente"
        class="border border-yellow-500/40 bg-yellow-900/10 rounded-xl p-4 space-y-3">
        <div class="flex items-center gap-2">
          <span class="text-yellow-400 text-lg">⏸️</span>
          <p class="text-yellow-300 text-sm font-semibold">El agente necesita tu ayuda para continuar</p>
        </div>
        <p class="text-gray-300 text-sm">{{ store.inputPendiente.mensaje }}</p>

        <img v-if="store.inputPendiente.screenshotB64"
          :src="'data:image/png;base64,' + store.inputPendiente.screenshotB64"
          alt="Pantalla del agente"
          class="w-full rounded-lg border border-gray-600 max-h-64 object-contain bg-gray-900" />

        <div class="flex gap-2">
          <input v-model="inputValor"
            :type="store.inputPendiente.tipo === 'pin_facebook' ? 'password' : 'text'"
            :inputmode="store.inputPendiente.tipo === 'pin_facebook' ? 'numeric' : 'text'"
            :placeholder="store.inputPendiente.tipo === 'pin_facebook' ? 'Ingresa el PIN' : 'Tu respuesta'"
            @keyup.enter="enviarInput"
            :class="store.inputPendiente.tipo === 'pin_facebook' ? 'tracking-widest' : ''"
            class="flex-1 bg-gray-900 border border-gray-600 rounded-xl px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-yellow-400" />
          <button @click="enviarInput" :disabled="!inputValor.trim() || enviandoInput"
            class="bg-yellow-500 hover:bg-yellow-400 disabled:opacity-40 text-gray-900 font-semibold text-sm px-4 rounded-xl transition-colors">
            {{ enviandoInput ? '...' : 'Enviar' }}
          </button>
        </div>
      </div>

      <!-- Resultado -->
      <div v-if="sincResultado && !store.sincronizando"
        :class="sincResultado.ok ? 'border-green-500/30 bg-green-900/10' : 'border-red-500/30 bg-red-900/10'"
        class="border rounded-xl p-3">
        <p :class="sincResultado.ok ? 'text-green-300' : 'text-red-300'" class="text-sm">
          {{ sincResultado.ok ? '✅' : '❌' }} {{ sincResultado.mensaje }}
        </p>
      </div>
    </div>

    <!-- ── Actividad reciente (dropdown) ──────────────────────────────────── -->
    <div class="bg-gray-800 border border-gray-700 rounded-2xl overflow-hidden">

      <!-- Cabecera clickeable -->
      <button @click="logsAbiertos = !logsAbiertos"
        class="w-full flex items-center justify-between px-5 py-4 hover:bg-gray-750 transition-colors">
        <div class="flex items-center gap-2">
          <p class="text-white font-semibold text-sm">Actividad reciente</p>
          <span v-if="store.logsHoy.length"
            class="bg-purple-600/30 text-purple-300 text-xs px-2 py-0.5 rounded-full">
            {{ store.logsHoy.length }} hoy
          </span>
        </div>
        <svg class="w-4 h-4 text-gray-400 transition-transform"
          :class="logsAbiertos ? 'rotate-180' : ''"
          fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      <!-- Contenido desplegable -->
      <div v-show="logsAbiertos" class="border-t border-gray-700">

        <!-- Tabs Hoy / Historial -->
        <div class="flex border-b border-gray-700">
          <button @click="tabActiva = 'hoy'"
            class="flex-1 py-2.5 text-xs font-semibold transition-colors"
            :class="tabActiva === 'hoy'
              ? 'text-purple-300 border-b-2 border-purple-500 -mb-px'
              : 'text-gray-400 hover:text-gray-200'">
            Hoy
            <span v-if="store.logsHoy.length" class="ml-1 opacity-70">({{ store.logsHoy.length }})</span>
          </button>
          <button @click="tabActiva = 'historial'"
            class="flex-1 py-2.5 text-xs font-semibold transition-colors"
            :class="tabActiva === 'historial'
              ? 'text-purple-300 border-b-2 border-purple-500 -mb-px'
              : 'text-gray-400 hover:text-gray-200'">
            Historial
            <span v-if="store.logs.length" class="ml-1 opacity-70">({{ store.logs.length }})</span>
          </button>
        </div>

        <!-- Lista de logs -->
        <div v-if="logsVisibles.length" class="divide-y divide-gray-700/50 max-h-80 overflow-y-auto">
          <div v-for="log in logsVisibles" :key="log.id"
            class="flex items-center gap-3 px-5 py-3">
            <span class="text-base shrink-0">
              {{ log.plataforma === 'facebook' ? '🔵' : log.plataforma === 'instagram' ? '🟣' : '🤖' }}
            </span>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <p class="text-sm text-white capitalize">{{ log.plataforma }}</p>
                <span class="text-xs px-2 py-0.5 rounded-full"
                  :class="{
                    'bg-green-900/40 text-green-300':   log.estado === 'completado',
                    'bg-red-900/40 text-red-300':       log.estado === 'error',
                    'bg-yellow-900/40 text-yellow-300': log.estado === 'ejecutando',
                  }">
                  {{ log.estado }}
                </span>
                <span v-if="duracion(log)" class="text-xs text-gray-500">{{ duracion(log) }}</span>
              </div>
              <p v-if="log.estado === 'completado'" class="text-xs text-gray-400 mt-0.5">
                {{ log.respuestas_enviadas ?? 0 }}
                respuesta{{ (log.respuestas_enviadas ?? 0) !== 1 ? 's' : '' }} enviada{{ (log.respuestas_enviadas ?? 0) !== 1 ? 's' : '' }}
              </p>
              <p v-if="log.error_mensaje" class="text-xs text-red-400 mt-0.5 truncate">
                {{ log.error_mensaje }}
              </p>
            </div>
            <span class="text-xs text-gray-500 shrink-0">{{ formatFecha(log.iniciado_en) }}</span>
          </div>
        </div>

        <div v-else class="px-5 py-6 text-center text-gray-500 text-sm">
          {{ tabActiva === 'hoy' ? 'Sin actividad hoy' : 'Sin registros' }}
        </div>
      </div>
    </div>

  </div>
</template>
