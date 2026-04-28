<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  publicacion: { type: Object, required: true },
  tipo:        { type: String, default: 'post' },  // 'post' | 'reel' | 'story'
})
const emit = defineEmits(['done', 'cerrar-error'])

// ── State ───────────────────────────────────────────────────────────────────
const progreso   = ref(0)
const fase       = ref('Iniciando conexión...')
const estado     = ref('publicando')   // 'publicando' | 'exito' | 'error'
const errorMsg   = ref('')
const horaPublicado = ref('')

// ── Computed ────────────────────────────────────────────────────────────────
const plataforma = computed(() => props.publicacion?.plataforma || 'facebook')
const thumbnail  = computed(() => props.publicacion?.imagen_url || props.publicacion?.video_url || null)
const esVideo    = computed(() => !!props.publicacion?.video_url)

const faseActual = computed(() => {
  const p = progreso.value
  if (estado.value === 'exito')  return '¡Publicado exitosamente!'
  if (estado.value === 'error')  return 'Error al publicar'
  if (p < 15)  return 'Iniciando conexión con Meta...'
  if (p < 35)  return 'Autenticando credenciales...'
  if (p < 60)  return 'Subiendo contenido...'
  if (p < 80)  return 'Procesando en servidores de Meta...'
  return 'Esperando confirmación...'
})

const colorBarra = computed(() => {
  if (estado.value === 'error') return '#ef4444'
  if (estado.value === 'exito') return '#22c55e'
  return '#a855f7'
})

// ── Progress animation ───────────────────────────────────────────────────────
let intervalId = null

onMounted(() => {
  // Animate from 0 → 90% over ~5s, then stall waiting for API
  // Speed: fast at first, slows down near 90%
  intervalId = setInterval(() => {
    if (estado.value !== 'publicando') return
    if (progreso.value >= 90) return  // stall until API responds
    const step = progreso.value < 50 ? 1.2 : progreso.value < 75 ? 0.7 : 0.3
    progreso.value = Math.min(90, progreso.value + step)
  }, 60)
})

onUnmounted(() => clearInterval(intervalId))

// ── API result handlers (called by parent) ──────────────────────────────────
function completar() {
  clearInterval(intervalId)
  progreso.value = 100
  estado.value   = 'exito'
  horaPublicado.value = new Date().toLocaleTimeString('es-CO', {
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  })
  setTimeout(() => emit('done'), 2500)
}

function fallar(msg) {
  clearInterval(intervalId)
  estado.value = 'error'
  errorMsg.value = msg || 'Error desconocido al publicar'
}

defineExpose({ completar, fallar })
</script>

<template>
  <!-- Fixed overlay — bottom-right, persistent -->
  <Teleport to="body">
    <Transition name="modal-slide">
      <div
        class="fixed bottom-6 right-6 z-[9999] w-80 rounded-2xl shadow-2xl overflow-hidden"
        style="background:#1e293b; border:1px solid rgba(168,85,247,0.3)">

        <!-- Header -->
        <div class="px-4 py-3 flex items-center gap-3"
          :style="estado === 'exito'
            ? 'background:rgba(22,163,74,0.2); border-bottom:1px solid rgba(22,163,74,0.3)'
            : estado === 'error'
              ? 'background:rgba(239,68,68,0.2); border-bottom:1px solid rgba(239,68,68,0.3)'
              : 'background:rgba(168,85,247,0.15); border-bottom:1px solid rgba(168,85,247,0.2)'">
          <!-- Spinner / icon -->
          <div class="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center"
            :style="estado === 'exito'
              ? 'background:rgba(22,163,74,0.3)'
              : estado === 'error'
                ? 'background:rgba(239,68,68,0.3)'
                : 'background:rgba(168,85,247,0.3)'">
            <span v-if="estado === 'exito'" class="text-lg">✅</span>
            <span v-else-if="estado === 'error'" class="text-lg">❌</span>
            <svg v-else class="w-5 h-5 animate-spin" style="color:#a855f7"
              fill="none" viewBox="0 0 24 24">
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
              <path class="opacity-75" fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
            </svg>
          </div>

          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-white leading-tight">
              <template v-if="estado === 'publicando'">
                Publicando {{ tipo === 'story' ? 'story' : tipo === 'reel' ? 'reel' : 'post' }}...
              </template>
              <template v-else-if="estado === 'exito'">
                ¡Publicado!
              </template>
              <template v-else>
                Error al publicar
              </template>
            </p>
            <p class="text-xs mt-0.5"
              :style="estado === 'exito' ? 'color:#4ade80' : estado === 'error' ? 'color:#f87171' : 'color:#c084fc'">
              {{ plataforma === 'facebook' ? '📘 Facebook' : '📸 Instagram' }}
            </p>
          </div>

          <!-- Lock icon — can't close while publishing -->
          <span v-if="estado === 'publicando'" class="text-gray-500 text-xs" title="No se puede cerrar hasta completar">🔒</span>
          <button v-else-if="estado === 'error'"
            @click="emit('cerrar-error')"
            class="text-gray-400 hover:text-white transition-colors text-lg leading-none">✕</button>
        </div>

        <!-- Thumbnail + progress -->
        <div class="p-4 space-y-3">

          <!-- Thumbnail row -->
          <div class="flex items-center gap-3">
            <div class="flex-shrink-0 rounded-xl overflow-hidden bg-gray-800"
              :style="tipo === 'story' ? 'width:36px; height:64px' : 'width:56px; height:56px'">
              <video v-if="esVideo && thumbnail" :src="thumbnail"
                muted preload="metadata" class="w-full h-full object-cover"
                @loadeddata="(e) => e.target.currentTime = 0.1" />
              <img v-else-if="thumbnail" :src="thumbnail" class="w-full h-full object-cover" />
              <div v-else class="w-full h-full flex items-center justify-center text-xl">
                {{ tipo === 'story' ? '📸' : tipo === 'reel' ? '🎬' : '📝' }}
              </div>
            </div>
            <div class="flex-1 min-w-0">
              <p class="text-xs text-gray-400 line-clamp-2 leading-relaxed">
                {{ publicacion.texto_generado || 'Sin texto' }}
              </p>
            </div>
          </div>

          <!-- Progress bar -->
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-xs text-gray-400">{{ faseActual }}</span>
              <span class="text-xs font-bold tabular-nums"
                :style="{ color: colorBarra }">
                {{ Math.round(progreso) }}%
              </span>
            </div>
            <div class="w-full rounded-full overflow-hidden" style="height:6px; background:#0f172a">
              <div class="h-full rounded-full transition-all duration-500"
                :style="{ width: progreso + '%', background: colorBarra, boxShadow: estado === 'publicando' ? `0 0 8px ${colorBarra}` : 'none' }" />
            </div>
          </div>

          <!-- Error message -->
          <div v-if="estado === 'error'" class="text-xs text-red-300 leading-relaxed"
            style="background:rgba(239,68,68,0.1); padding:8px 10px; border-radius:8px; border:1px solid rgba(239,68,68,0.2)">
            {{ errorMsg }}
          </div>

          <!-- Success info -->
          <div v-if="estado === 'exito'" class="text-xs text-green-300 flex items-center gap-1.5"
            style="background:rgba(22,163,74,0.1); padding:8px 10px; border-radius:8px; border:1px solid rgba(22,163,74,0.2)">
            <span>🕐</span>
            <span>Publicado a las {{ horaPublicado }}</span>
          </div>

          <!-- Lock notice -->
          <p v-if="estado === 'publicando'" class="text-center text-xs text-gray-600">
            No cierres esta ventana
          </p>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.modal-slide-enter-active { animation: slideIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1); }
.modal-slide-leave-active  { animation: slideIn 0.25s ease-in reverse; }

@keyframes slideIn {
  from { opacity: 0; transform: translateY(20px) scale(0.95); }
  to   { opacity: 1; transform: translateY(0)   scale(1); }
}

.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
