<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center p-4" style="background:rgba(0,0,0,0.75)"
    @mousedown.self="cerrar">
    <div class="rounded-2xl border border-gray-700 w-full flex flex-col"
      style="background:#1e293b; max-width:540px; max-height:92vh">

      <!-- Header -->
      <div class="flex items-center justify-between px-6 py-4 border-b border-gray-700 flex-shrink-0">
        <div class="flex items-center gap-2">
          <span class="text-xl">{{ CONFIG[props.tipo].emoji }}</span>
          <h2 class="text-lg font-bold text-white">Nuevo {{ CONFIG[props.tipo].label }}</h2>
        </div>
        <button @click="cerrar" class="text-gray-400 hover:text-white text-xl leading-none">✕</button>
      </div>

      <!-- Step indicator -->
      <div class="flex items-center gap-2 px-6 pt-4 pb-2 flex-shrink-0">
        <template v-for="(s, i) in pasos" :key="i">
          <div class="flex items-center gap-1.5">
            <div class="w-6 h-6 rounded-full text-xs font-bold flex items-center justify-center transition-all"
              :class="paso >= i + 1 ? 'bg-purple-600 text-white' : 'bg-gray-700 text-gray-400'">
              {{ i + 1 }}
            </div>
            <span class="text-xs font-medium hidden sm:block"
              :class="paso >= i + 1 ? 'text-purple-300' : 'text-gray-500'">{{ s }}</span>
          </div>
          <div v-if="i < pasos.length - 1" class="w-6 h-px flex-shrink-0"
            :class="paso > i + 1 ? 'bg-purple-600' : 'bg-gray-700'"></div>
        </template>
      </div>

      <!-- Body scrollable -->
      <div class="overflow-y-auto flex-1 px-6 py-4 space-y-5">

        <!-- ══ PASO 1: Producto + Plataforma ══ -->
        <template v-if="paso === 1">
          <div>
            <label class="block text-sm text-gray-400 mb-1.5">Producto <span class="text-red-400">*</span></label>
            <select v-model="form.producto_id"
              class="w-full text-sm text-white rounded-xl px-3 py-2.5 border border-gray-600 focus:outline-none focus:border-purple-500 transition-colors"
              style="background:#0f172a">
              <option value="">Selecciona un producto...</option>
              <option v-for="p in productosStore.productos" :key="p.id" :value="p.id">{{ p.nombre }}</option>
            </select>
          </div>

          <div>
            <label class="block text-sm text-gray-400 mb-1.5">Plataforma <span class="text-red-400">*</span></label>
            <div class="grid grid-cols-2 gap-2">
              <button v-for="plat in plataformas" :key="plat.value"
                @click="form.plataforma = plat.value"
                class="flex items-center gap-2 px-4 py-3 rounded-xl border text-sm font-medium transition-all"
                :class="form.plataforma === plat.value
                  ? 'border-purple-500 bg-purple-900/30 text-white'
                  : 'border-gray-700 text-gray-400 hover:border-gray-500 hover:text-gray-200'">
                <span>{{ plat.emoji }}</span><span>{{ plat.label }}</span>
              </button>
            </div>
          </div>
        </template>

        <!-- ══ PASO 2: Imágenes / Media ══ -->
        <template v-else-if="paso === 2">

          <!-- Fotos del producto -->
          <div v-if="cargandoFotos" class="flex items-center gap-2 text-sm text-gray-500">
            <div class="animate-spin w-4 h-4 border-2 border-purple-500 border-t-transparent rounded-full"></div>
            Cargando fotos del producto...
          </div>
          <div v-else-if="fotosProducto.length">
            <label class="block text-sm text-gray-400 mb-2">Fotos del producto</label>
            <div class="flex gap-2 overflow-x-auto pb-1">
              <button v-for="foto in fotosProducto" :key="foto.id"
                @click="toggleFotoProducto(foto)"
                class="flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all"
                :class="isSelected(foto.url_cloudinary)
                  ? 'border-purple-500 ring-2 ring-purple-500/30'
                  : 'border-gray-700 hover:border-gray-500'"
                style="width:64px; height:64px">
                <img :src="foto.url_cloudinary" class="w-full h-full object-cover" />
              </button>
            </div>
          </div>

          <!-- Upload zone -->
          <label class="block cursor-pointer">
            <input ref="fileInput" type="file" class="hidden"
              :multiple="props.tipo === 'post'"
              :accept="CONFIG[props.tipo].accept"
              @change="onFileChange" />
            <div class="flex items-center justify-center gap-2 px-4 py-3 rounded-xl border border-dashed text-sm transition-all"
              :class="uploadando
                ? 'border-purple-500 bg-purple-900/10 text-purple-300'
                : 'border-gray-600 text-gray-400 hover:border-purple-500 hover:text-white hover:bg-purple-900/10'">
              <span>{{ uploadando ? '⏳' : '📎' }}</span>
              <span>{{ uploadando ? `Subiendo...` : `Subir ${CONFIG[props.tipo].uploadLabel}` }}</span>
            </div>
          </label>

          <!-- Seleccionadas -->
          <div v-if="mediasSeleccionadas.length">
            <div class="flex items-center justify-between mb-2">
              <label class="text-sm text-gray-400">
                Seleccionadas ({{ mediasSeleccionadas.length }}{{ props.tipo === 'post' ? '/10' : '' }})
              </label>
              <button @click="limpiarMedias" class="text-xs text-gray-500 hover:text-red-400 transition-colors">
                Limpiar todo
              </button>
            </div>

            <!-- Thumbnails con acciones -->
            <div class="flex gap-2 overflow-x-auto pb-1">
              <div v-for="(media, idx) in mediasSeleccionadas" :key="idx"
                class="relative flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all"
                :class="mejorandoIdx === idx ? 'border-purple-500' : 'border-gray-600'"
                style="width:80px; height:80px">
                <!-- Thumbnail -->
                <img v-if="!media.is_video" :src="media.url" class="w-full h-full object-cover" />
                <video v-else :src="media.url" muted class="w-full h-full object-cover"></video>

                <!-- Uploading overlay -->
                <div v-if="media.uploading"
                  class="absolute inset-0 flex items-center justify-center"
                  style="background:rgba(0,0,0,0.6)">
                  <div class="animate-spin w-5 h-5 border-2 border-purple-400 border-t-transparent rounded-full"></div>
                </div>

                <!-- Action buttons (hidden while uploading) -->
                <div v-else class="absolute inset-0 flex flex-col items-end justify-between p-1">
                  <!-- Remove -->
                  <button @click.stop="removeMedia(idx)"
                    class="w-5 h-5 rounded-full flex items-center justify-center text-xs font-bold transition-colors"
                    style="background:rgba(220,38,38,0.85); color:white">✕</button>
                  <!-- Mejorar con IA -->
                  <button @click.stop="abrirMejora(idx)"
                    class="w-5 h-5 rounded-full flex items-center justify-center text-xs transition-colors"
                    :class="mejorandoIdx === idx ? 'bg-purple-500 text-white' : 'bg-black/60 text-white hover:bg-purple-700'"
                    title="Mejorar con IA">✨</button>
                </div>
              </div>
            </div>

            <!-- Panel mejorar / generar con IA -->
            <div v-if="mejorandoIdx !== null" class="mt-3 rounded-xl border border-purple-700/50 p-4 space-y-3"
              style="background:#0f172a">
              <div class="flex items-center justify-between">
                <p class="text-sm font-semibold text-purple-300">
                  {{ mejorandoTipoSalida === 'video' ? '🎬 Generar video con IA' : '✨ Mejorar imagen con IA' }}
                </p>
                <button @click="mejorandoIdx = null" class="text-gray-500 hover:text-white text-xs">✕</button>
              </div>

              <!-- Toggle imagen / video (solo para reel/story con imagen base) -->
              <div v-if="puedeGenerarVideo" class="flex gap-1 p-1 rounded-xl" style="background:#1e293b">
                <button
                  @click="mejorandoTipoSalida = 'video'"
                  class="flex-1 py-1.5 text-xs font-medium rounded-lg transition-all"
                  :class="mejorandoTipoSalida === 'video'
                    ? 'bg-purple-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'">
                  🎬 Generar video
                </button>
                <button
                  @click="mejorandoTipoSalida = 'imagen'"
                  class="flex-1 py-1.5 text-xs font-medium rounded-lg transition-all"
                  :class="mejorandoTipoSalida === 'imagen'
                    ? 'bg-purple-600 text-white'
                    : 'text-gray-400 hover:text-gray-200'">
                  🖼️ Mejorar imagen
                </button>
              </div>

              <!-- Idea input -->
              <div>
                <label class="block text-xs text-gray-400 mb-1">
                  {{ mejorandoTipoSalida === 'video' ? 'Describe el video que quieres generar' : 'Describe qué quieres generar' }}
                </label>
                <textarea v-model="mejorandoIdea" rows="2"
                  :placeholder="mejorandoTipoSalida === 'video'
                    ? 'Ej: video mostrando el producto en uso, fondo oscuro, efecto dinámico...'
                    : 'Ej: imagen con fondo negro, producto destacado, estilo moderno...'"
                  class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none"
                  style="background:#1e293b"></textarea>
              </div>

              <!-- Modo selector -->
              <div class="grid grid-cols-4 gap-1">
                <button v-for="m in modos" :key="m.value"
                  @click="mejorandoModo = m.value"
                  class="py-1.5 text-xs rounded-lg border transition-all"
                  :class="mejorandoModo === m.value
                    ? 'border-purple-500 bg-purple-900/40 text-purple-200'
                    : 'border-gray-700 text-gray-500 hover:border-gray-500 hover:text-gray-300'">
                  {{ m.label }}
                </button>
              </div>

              <!-- Info video -->
              <p v-if="mejorandoTipoSalida === 'video'" class="text-xs text-gray-500">
                ⏱️ La generación de video puede tomar 1-3 minutos. La imagen seleccionada se usa como referencia visual.
              </p>

              <!-- Estado / botón -->
              <div v-if="mejorandoEstado === 'generando'" class="flex items-center gap-2 text-sm text-purple-300">
                <div class="animate-spin w-4 h-4 border-2 border-purple-400 border-t-transparent rounded-full flex-shrink-0"></div>
                {{ mejorandoTipoSalida === 'video' ? 'Generando video con IA... puede tomar 1-3 min' : 'Generando imagen con IA... puede tomar hasta 30s' }}
              </div>
              <div v-else-if="mejorandoEstado === 'error'" class="text-xs text-red-400">
                ❌ Error generando. Intenta de nuevo.
              </div>
              <button v-else
                @click="ejecutarMejora"
                :disabled="!mejorandoIdea.trim()"
                class="w-full py-2 text-sm font-semibold text-white rounded-xl transition-colors"
                :class="!mejorandoIdea.trim() ? 'bg-gray-700 cursor-not-allowed opacity-60' : 'bg-purple-600 hover:bg-purple-700'">
                {{ mejorandoTipoSalida === 'video' ? '🎬 Generar video' : '✨ Generar imagen' }}
              </button>
            </div>

            <!-- Preview principal -->
            <div class="mt-3 rounded-xl overflow-hidden border border-gray-700">
              <!-- Carousel (post con >1 imagen) -->
              <div v-if="props.tipo === 'post' && mediasSeleccionadas.length > 1"
                class="flex gap-2 overflow-x-auto p-2 snap-x snap-mandatory"
                style="background:#0f172a; height:200px">
                <div v-for="(media, i) in mediasSeleccionadas" :key="i"
                  class="snap-center flex-shrink-0 rounded-lg overflow-hidden border border-gray-700"
                  style="width:190px; height:190px">
                  <img v-if="!media.is_video" :src="media.url" class="w-full h-full object-cover" />
                  <video v-else :src="media.url" muted autoplay loop class="w-full h-full object-cover"></video>
                </div>
              </div>
              <!-- Single preview (post 1 imagen / reel / story) -->
              <div v-else
                class="w-full overflow-hidden flex items-center justify-center"
                style="background:#0f172a"
                :style="CONFIG[props.tipo].previewStyle">
                <img v-if="!mediasSeleccionadas[0].is_video"
                  :src="mediasSeleccionadas[0].url"
                  class="w-full h-full object-cover block" />
                <video v-else
                  :src="mediasSeleccionadas[0].url"
                  controls muted
                  class="w-full h-full object-cover block"></video>
              </div>
            </div>
          </div>

          <!-- Placeholder sin media -->
          <div v-else class="rounded-xl border border-dashed border-gray-700 p-6 text-center">
            <div class="text-3xl mb-2">{{ CONFIG[props.tipo].placeholder }}</div>
            <p class="text-sm text-gray-500">
              Selecciona fotos del producto o sube archivos<br>
              <span v-if="props.tipo === 'post'" class="text-xs text-gray-600">Hasta 10 imágenes para carrusel</span>
              <span v-else class="text-xs text-gray-600">Sube un video directo, o una imagen para generar video con IA ✨</span>
            </p>
          </div>

        </template>

        <!-- ══ PASO 3: Descripción + Programar ══ -->
        <template v-else-if="paso === 3">
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <label class="text-sm text-gray-400">
                Descripción <span class="text-gray-600 text-xs">(opcional)</span>
              </label>
              <button @click="generarTexto"
                :disabled="generandoTexto"
                class="flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-lg border transition-all"
                :class="generandoTexto
                  ? 'border-purple-700 bg-purple-900/20 text-purple-400 cursor-not-allowed'
                  : 'border-purple-600 bg-purple-900/30 text-purple-300 hover:bg-purple-900/50 hover:text-white'">
                <span v-if="generandoTexto"
                  class="w-3 h-3 border-2 border-purple-400 border-t-transparent rounded-full animate-spin inline-block"></span>
                <span v-else>✨</span>
                {{ generandoTexto ? 'Generando...' : (form.texto_generado ? 'Regenerar con IA' : 'Generar con IA') }}
              </button>
            </div>
            <textarea v-model="form.texto_generado" rows="5"
              :placeholder="generandoTexto ? 'Generando descripción con IA...' : `Escribe el texto o usa IA para generarlo automáticamente...`"
              :disabled="generandoTexto"
              class="w-full text-sm text-white rounded-xl px-3 py-2.5 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none transition-colors"
              :class="generandoTexto ? 'opacity-50 cursor-not-allowed' : ''"
              style="background:#0f172a"></textarea>
            <div class="text-right text-xs text-gray-600 mt-0.5">{{ form.texto_generado?.length || 0 }}/2000</div>
          </div>

          <div class="rounded-xl border border-gray-700 p-4" style="background:#0f172a">
            <label class="flex items-center gap-2 cursor-pointer select-none">
              <input type="checkbox" v-model="programar"
                class="rounded border-gray-600 text-purple-500 focus:ring-purple-500" />
              <span class="text-sm text-gray-300 font-medium">📅 Programar para más tarde</span>
            </label>
            <div v-if="programar" class="mt-3 space-y-2">
              <input type="datetime-local" v-model="form.publicar_en"
                class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500"
                style="background:#1e293b"
                :min="minDatetime" />
              <label class="flex items-center gap-2 cursor-pointer select-none">
                <input type="checkbox" v-model="form.auto_publicar"
                  class="rounded border-gray-600 text-purple-500 focus:ring-purple-500" />
                <span class="text-xs text-gray-400">Publicar automáticamente en la fecha</span>
              </label>
            </div>
          </div>
        </template>

      </div>

      <!-- Footer -->
      <div class="flex items-center gap-3 px-6 py-4 border-t border-gray-700 flex-shrink-0">
        <button v-if="paso > 1" @click="paso--"
          class="px-4 py-2 text-sm text-gray-300 hover:text-white bg-gray-700 hover:bg-gray-600 rounded-xl transition-colors">
          ← Atrás
        </button>
        <div class="flex-1"></div>
        <button v-if="paso < 3"
          @click="siguientePaso"
          :disabled="isNextDisabled"
          class="px-6 py-2 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="isNextDisabled ? 'bg-gray-600 cursor-not-allowed opacity-60' : 'bg-purple-600 hover:bg-purple-700'">
          Siguiente →
        </button>
        <button v-else
          @click="crear"
          :disabled="creando || hayUploadsPendientes"
          class="px-6 py-2 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="creando || hayUploadsPendientes ? 'bg-gray-600 cursor-not-allowed' : 'bg-purple-600 hover:bg-purple-700'">
          {{ creando ? '⟳ Creando...' : hayUploadsPendientes ? '⏳ Subiendo...' : (programar ? '📅 Programar' : '📝 Crear borrador') }}
        </button>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onUnmounted } from 'vue'
import { usePublicacionesStore } from '../stores/publicaciones'
import { useProductosStore } from '../stores/productos'
import api from '../api/index'

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  tipo: { type: String, required: true }, // 'post' | 'reel' | 'story'
})
const emit = defineEmits(['update:modelValue', 'creada'])

const pubStore = usePublicacionesStore()
const productosStore = useProductosStore()

// ── Config por tipo ────────────────────────────────────────────────────────
const CONFIG = {
  post: {
    emoji: '📝', label: 'Post',
    mediaLabel: 'Imágenes',
    uploadLabel: 'imágenes (hasta 10)',
    accept: 'image/*,video/*',
    placeholder: '🖼️',
    previewStyle: 'height:220px',
  },
  reel: {
    emoji: '🎬', label: 'Reel',
    mediaLabel: 'Video',
    uploadLabel: 'video',
    accept: 'video/*,image/*',
    placeholder: '🎬',
    previewStyle: 'height:280px',
  },
  story: {
    emoji: '📸', label: 'Story',
    mediaLabel: 'Imagen o video',
    uploadLabel: 'imagen o video',
    accept: 'image/*,video/*',
    placeholder: '📸',
    previewStyle: 'height:280px',
  },
}

const plataformas = [
  { value: 'facebook', emoji: '📘', label: 'Facebook' },
  { value: 'instagram', emoji: '📸', label: 'Instagram' },
]

const modos = [
  { value: 'llamativo',   label: '🔥 Llamativo' },
  { value: 'informativo', label: '📋 Info' },
  { value: 'lifestyle',   label: '✨ Lifestyle' },
  { value: 'conceptual',  label: '🎨 Concepto' },
]

const pasos = computed(() =>
  props.tipo === 'post'
    ? ['Producto', 'Imágenes', 'Descripción']
    : ['Producto', 'Video / Imagen', 'Descripción']
)

// ── State ──────────────────────────────────────────────────────────────────
const paso         = ref(1)
const creando      = ref(false)
const uploadando   = ref(false)
const cargandoFotos = ref(false)
const fotosProducto = ref([])
const programar    = ref(false)
const fileInput    = ref(null)
const generandoTexto = ref(false)

// mediasSeleccionadas: { url: string, is_video: boolean, uploading: boolean }
const mediasSeleccionadas = ref([])

// Mejorar con IA / Generar video
const mejorandoIdx        = ref(null)
const mejorandoIdea       = ref('')
const mejorandoModo       = ref('llamativo')
const mejorandoEstado     = ref(null) // null | 'generando' | 'error'
const mejorandoTipoSalida = ref('imagen') // 'imagen' | 'video'
let   pollingTimer        = null

// true cuando el item seleccionado es imagen Y estamos en reel/story
const puedeGenerarVideo = computed(() => {
  if (props.tipo === 'post') return false
  if (mejorandoIdx.value === null) return false
  return !mediasSeleccionadas.value[mejorandoIdx.value]?.is_video
})

const form = reactive({
  producto_id: '',
  plataforma: 'instagram',
  texto_generado: '',
  publicar_en: '',
  auto_publicar: false,
})

// ── Computed ───────────────────────────────────────────────────────────────
const hayUploadsPendientes = computed(() =>
  mediasSeleccionadas.value.some(m => m.uploading)
)

const isNextDisabled = computed(() => {
  if (paso.value === 1) return !form.producto_id || !form.plataforma
  return false // media es opcional en paso 2
})

const minDatetime = computed(() => {
  const now = new Date()
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset())
  return now.toISOString().slice(0, 16)
})

// ── Helpers ────────────────────────────────────────────────────────────────
function esVideo(url) {
  return !!(url?.match(/\.(mp4|mov|avi|webm)$/i) || url?.includes('/video'))
}

function isSelected(url) {
  return mediasSeleccionadas.value.some(m => m.url === url)
}

// ── Fotos del producto ────────────────────────────────────────────────────
watch(() => form.producto_id, async (id) => {
  fotosProducto.value = []
  if (!id) return
  cargandoFotos.value = true
  try {
    const res = await api.get(`/productos/${id}/fotos`)
    fotosProducto.value = res.data || []
  } catch {
    fotosProducto.value = []
  } finally {
    cargandoFotos.value = false
  }
})

function toggleFotoProducto(foto) {
  const url = foto.url_cloudinary
  if (props.tipo === 'post') {
    // carrusel: toggle add/remove
    const idx = mediasSeleccionadas.value.findIndex(m => m.url === url)
    if (idx !== -1) {
      mediasSeleccionadas.value.splice(idx, 1)
    } else if (mediasSeleccionadas.value.length < 10) {
      mediasSeleccionadas.value.push({ url, is_video: esVideo(url), uploading: false })
    }
  } else {
    // reel/story: solo 1
    mediasSeleccionadas.value = [{ url, is_video: esVideo(url), uploading: false }]
  }
}

function removeMedia(idx) {
  if (mejorandoIdx.value === idx) mejorandoIdx.value = null
  mediasSeleccionadas.value.splice(idx, 1)
}

function limpiarMedias() {
  mediasSeleccionadas.value = []
  mejorandoIdx.value = null
}

// ── Upload ─────────────────────────────────────────────────────────────────
async function onFileChange(e) {
  const files = Array.from(e.target.files || [])
  if (!files.length) return

  // Determinar cuántos archivos procesar según tipo
  const filesToProcess = []
  for (const file of files) {
    if (props.tipo !== 'post') {
      filesToProcess.push(file)
      break // reel/story: solo 1
    }
    if (mediasSeleccionadas.value.length + filesToProcess.length >= 10) break
    filesToProcess.push(file)
  }
  if (!filesToProcess.length) return

  // Para reel/story: limpiar selección previa
  if (props.tipo !== 'post') mediasSeleccionadas.value = []

  // 1. Agregar TODOS los blob URLs inmediatamente para preview instantáneo
  const blobEntries = filesToProcess.map(file => ({
    blobUrl: URL.createObjectURL(file),
    file,
    isVid: file.type.startsWith('video/'),
  }))

  for (const { blobUrl, isVid } of blobEntries) {
    mediasSeleccionadas.value.push({ url: blobUrl, is_video: isVid, uploading: true })
  }

  uploadando.value = true

  // 2. Subir todos en paralelo y actualizar cada item cuando termine
  await Promise.all(blobEntries.map(async ({ blobUrl, file }) => {
    try {
      const fd = new FormData()
      fd.append('archivos', file)
      const res = await api.post('/publicaciones/upload-imagen', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      const uploaded = Array.isArray(res.data) ? res.data[0] : res.data
      URL.revokeObjectURL(blobUrl)
      const idx = mediasSeleccionadas.value.findIndex(m => m.url === blobUrl)
      if (idx !== -1) {
        mediasSeleccionadas.value.splice(idx, 1, {
          url: uploaded.url,
          is_video: uploaded.media_type === 'video',
          uploading: false,
        })
      }
    } catch (err) {
      console.warn('Upload failed:', file.name, err)
      URL.revokeObjectURL(blobUrl)
      const idx = mediasSeleccionadas.value.findIndex(m => m.url === blobUrl)
      if (idx !== -1) mediasSeleccionadas.value.splice(idx, 1)
    }
  }))

  uploadando.value = false
  if (fileInput.value) fileInput.value.value = ''
}

// ── Mejorar con IA ─────────────────────────────────────────────────────────
function abrirMejora(idx) {
  if (mejorandoIdx.value === idx) {
    mejorandoIdx.value = null
    return
  }
  mejorandoIdx.value = idx
  mejorandoIdea.value = ''
  mejorandoEstado.value = null
  stopPolling()
  // Para reels/stories con imagen: default a generar video
  const esImg = !mediasSeleccionadas.value[idx]?.is_video
  mejorandoTipoSalida.value = (props.tipo !== 'post' && esImg) ? 'video' : 'imagen'
}

async function ejecutarMejora() {
  if (!mejorandoIdea.value.trim()) return
  mejorandoEstado.value = 'generando'

  const baseUrl = mediasSeleccionadas.value[mejorandoIdx.value]?.url || ''
  const idxSnapshot = mejorandoIdx.value

  try {
    const res = await api.post('/contenido-automatico/generar', {
      producto_id: Number(form.producto_id),
      imagen_base_url: baseUrl,
      idea_usuario: mejorandoIdea.value,
      prompt_generado: mejorandoIdea.value,
      tipo: mejorandoTipoSalida.value,
      formato: props.tipo,
      modo: mejorandoModo.value,
      auto_publicar: false,
    })
    const contenidoId = res.data.id
    // Polling
    stopPolling()
    pollingTimer = setInterval(async () => {
      try {
        const poll = await api.get(`/contenido-automatico/${contenidoId}/estado`)
        const { estado, resultado_url } = poll.data
        if (estado === 'listo' && resultado_url) {
          stopPolling()
          if (mediasSeleccionadas.value[idxSnapshot] !== undefined) {
            const tipoFinal = mejorandoTipoSalida.value
            mediasSeleccionadas.value[idxSnapshot] = {
              url: resultado_url,
              is_video: tipoFinal === 'video',
              uploading: false,
            }
          }
          mejorandoEstado.value = null
          mejorandoIdx.value = null
        } else if (estado === 'error') {
          stopPolling()
          mejorandoEstado.value = 'error'
        }
      } catch {
        stopPolling()
        mejorandoEstado.value = 'error'
      }
    }, 3000)
  } catch {
    mejorandoEstado.value = 'error'
  }
}

function stopPolling() {
  if (pollingTimer) { clearInterval(pollingTimer); pollingTimer = null }
}

onUnmounted(stopPolling)

// ── Generar texto con IA ──────────────────────────────────────────────────
async function generarTexto() {
  if (!form.producto_id || !form.plataforma || generandoTexto.value) return
  generandoTexto.value = true
  try {
    const res = await api.post('/publicaciones/generar-texto', {
      producto_id: Number(form.producto_id),
      plataforma: form.plataforma,
    })
    form.texto_generado = res.data.texto || ''
  } catch (e) {
    console.warn('Error generando texto:', e)
  } finally {
    generandoTexto.value = false
  }
}

// ── Navegación ────────────────────────────────────────────────────────────
function siguientePaso() {
  if (isNextDisabled.value) return
  paso.value++
  // Al llegar al paso 3, auto-generar texto si no hay uno ya
  if (paso.value === 3 && !form.texto_generado) {
    generarTexto()
  }
}

// ── Crear ──────────────────────────────────────────────────────────────────
async function crear() {
  if (hayUploadsPendientes.value) return
  creando.value = true
  try {
    // Construir media_attachments en formato {url, media_type}
    const mediaAttachments = mediasSeleccionadas.value.map(m => ({
      url: m.url,
      media_type: m.is_video ? 'video' : 'image',
    }))

    const primera = mediasSeleccionadas.value[0]
    const payload = {
      producto_id: Number(form.producto_id),
      tipo_publicacion: props.tipo,
      plataforma: form.plataforma,
      texto_generado: form.texto_generado || null,
      imagen_url: primera && !primera.is_video ? primera.url : null,
      video_url: primera?.is_video ? primera.url : null,
      media_attachments: mediaAttachments.length > 0 ? mediaAttachments : null,
      publicar_en: programar.value && form.publicar_en ? form.publicar_en : null,
      auto_publicar: programar.value ? form.auto_publicar : false,
    }
    const pub = await pubStore.crearPublicacion(payload)
    emit('creada', pub)
    cerrar()
  } catch (e) {
    console.error('Error creando publicación:', e)
  } finally {
    creando.value = false
  }
}

// ── Cerrar / reset ────────────────────────────────────────────────────────
function cerrar() {
  stopPolling()
  emit('update:modelValue', false)
}

watch(() => props.modelValue, (val) => {
  if (val) {
    paso.value = 1
    Object.assign(form, {
      producto_id: '', plataforma: 'instagram',
      texto_generado: '', publicar_en: '', auto_publicar: false,
    })
    programar.value = false
    fotosProducto.value = []
    mediasSeleccionadas.value = []
    mejorandoIdx.value = null
    mejorandoEstado.value = null
    mejorandoTipoSalida.value = 'imagen'
    generandoTexto.value = false
    stopPolling()
    productosStore.cargarProductos()
  }
})
</script>
