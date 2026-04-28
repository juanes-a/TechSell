<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useContenidoAutomaticoStore } from '../stores/contenidoAutomatico'
import api from '../api/index'

const props = defineProps({
  publicacion:      { type: Object, required: true },
  modelValue:       { type: String, default: null },   // imagen_url
  videoUrl:         { type: String, default: null },
  fotosProducto:    { type: Array,  default: () => [] },
  mediaAttachments: { type: Array,  default: () => [] }, // carrusel items
})
const emit = defineEmits(['update:modelValue', 'update:videoUrl', 'update:mediaAttachments', 'error'])

// ── Carousel mode ────────────────────────────────────────────────────────────
const modoCarrusel  = ref((props.mediaAttachments?.length ?? 0) > 0)
const subiendoItems = ref(false)

const carouselSeleccionado = ref(null)
const promptEdicionCarrusel = ref('')
const editandoCarrusel = ref(false)
const promptEdicionImagen = ref('')
const editandoImagen = ref(false)

function primerIndiceImagen(items = []) {
  return items.findIndex(item => item?.media_type === 'image')
}

function sincronizarSeleccionCarrusel(items = props.mediaAttachments || []) {
  const hayItems = items.length > 0
  modoCarrusel.value = hayItems || (modoCarrusel.value && !props.modelValue)

  if (!hayItems) {
    carouselSeleccionado.value = null
    promptEdicionCarrusel.value = ''
    return
  }

  const seleccionActual = carouselSeleccionado.value
  const itemActual = seleccionActual !== null ? items[seleccionActual] : null
  if (itemActual?.media_type === 'image') return

  const primerEditable = primerIndiceImagen(items)
  carouselSeleccionado.value = primerEditable >= 0 ? primerEditable : null
  promptEdicionCarrusel.value = ''
}

watch(() => props.mediaAttachments, sincronizarSeleccionCarrusel, { immediate: true })

async function handleCarouselUpload(event) {
  const files = Array.from(event.target.files)
  if (!files.length) return
  subiendoItems.value = true
  emit('error', '')
  try {
    const nuevos = []
    for (const file of files) {
      const formData = new FormData()
      formData.append('archivos', file)
      const res = await api.post('/publicaciones/upload-imagen', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      // endpoint returns array
      nuevos.push(...res.data)
    }
    emit('update:mediaAttachments', [...(props.mediaAttachments || []), ...nuevos])
  } catch {
    emit('error', 'Error subiendo archivos. Intenta de nuevo.')
  } finally {
    subiendoItems.value = false
    event.target.value = ''
  }
}

function quitarItemCarrusel(index) {
  const updated = [...(props.mediaAttachments || [])]
  updated.splice(index, 1)
  emit('update:mediaAttachments', updated)
  if (carouselSeleccionado.value === index) {
    carouselSeleccionado.value = null
    promptEdicionCarrusel.value = ''
  } else if (carouselSeleccionado.value !== null && carouselSeleccionado.value > index) {
    carouselSeleccionado.value -= 1
  }
}

function seleccionarItemCarrusel(index) {
  carouselSeleccionado.value = index
  promptEdicionCarrusel.value = ''
  emit('error', '')
}

async function editarItemCarruselConIA() {
  if (carouselSeleccionado.value === null) {
    emit('error', 'Selecciona una imagen del carrusel para editar.')
    return
  }
  if (!promptEdicionCarrusel.value.trim()) {
    emit('error', 'Escribe una instruccion para editar la imagen.')
    return
  }

  const item = (props.mediaAttachments || [])[carouselSeleccionado.value]
  if (!item || item.media_type !== 'image') {
    emit('error', 'Solo se pueden editar con IA las imagenes del carrusel.')
    return
  }

  editandoCarrusel.value = true
  emit('error', '')
  try {
    const res = await api.post('/publicaciones/editar-media-ia', {
      image_url: item.url,
      prompt: promptEdicionCarrusel.value.trim(),
      formato: props.publicacion.tipo_publicacion || 'post',
      producto_id: props.publicacion.producto_id,
    })
    const updated = [...(props.mediaAttachments || [])]
    updated[carouselSeleccionado.value] = res.data
    emit('update:mediaAttachments', updated)
    promptEdicionCarrusel.value = ''
  } catch (e) {
    emit('error', e?.response?.data?.detail || 'No se pudo editar la imagen.')
  } finally {
    editandoCarrusel.value = false
  }
}

async function editarImagenPrincipalConIA() {
  if (!props.modelValue) {
    emit('error', 'Selecciona una imagen para editar.')
    return
  }
  if (!promptEdicionImagen.value.trim()) {
    emit('error', 'Escribe una instruccion para editar la imagen.')
    return
  }

  editandoImagen.value = true
  emit('error', '')
  try {
    const res = await api.post('/publicaciones/editar-media-ia', {
      image_url: props.modelValue,
      prompt: promptEdicionImagen.value.trim(),
      formato: props.publicacion.tipo_publicacion || 'post',
      producto_id: props.publicacion.producto_id,
    })
    emit('update:modelValue', res.data.url)
    uploadStatus.value = 'done'
    currentPreviewKey.value++
    promptEdicionImagen.value = ''
  } catch (e) {
    emit('error', e?.response?.data?.detail || 'No se pudo editar la imagen.')
  } finally {
    editandoImagen.value = false
  }
}

function agregarFotoProductoAlCarrusel(url) {
  const ya = (props.mediaAttachments || []).some(m => m.url === url)
  if (ya) return
  emit('update:mediaAttachments', [...(props.mediaAttachments || []), { url, media_type: 'image' }])
}

const contenidoStore = useContenidoAutomaticoStore()

// ── Tipo detection ──────────────────────────────────────────────────────────
// story: detect by which URL field is populated; default to image
const tipoMedia = computed(() => {
  const tipo = props.publicacion.tipo_publicacion
  if (tipo === 'reel') return 'video'
  if (tipo === 'story') return props.publicacion.video_url ? 'video' : 'image'
  return 'image'
})

// ── Image state ─────────────────────────────────────────────────────────────
const subiendo     = ref(false)
const uploadStatus = ref('idle')   // 'idle' | 'done' | 'error'
const currentPreviewKey = ref(0)
const modoGaleria  = ref(false)

function seleccionarImagen(url) {
  emit('update:modelValue', url)
  uploadStatus.value = 'done'
  currentPreviewKey.value++
  modoGaleria.value  = false
}

function quitarImagen() {
  emit('update:modelValue', null)
  uploadStatus.value = 'idle'
  modoGaleria.value  = false
}

async function handleFileUpload(event) {
  const file = event.target.files[0]
  if (!file) return

  const blobUrl = URL.createObjectURL(file)
  emit('update:modelValue', blobUrl)
  subiendo.value     = true
  uploadStatus.value = 'idle'
  modoGaleria.value  = false
  emit('error', '')

  try {
    const formData = new FormData()
    formData.append('archivos', file)
    const res = await api.post('/publicaciones/upload-imagen', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    URL.revokeObjectURL(blobUrl)
    // endpoint returns array of MediaAttachment
    emit('update:modelValue', res.data[0]?.url ?? null)
    uploadStatus.value = 'done'
    currentPreviewKey.value++
  } catch {
    URL.revokeObjectURL(blobUrl)
    emit('update:modelValue', null)
    uploadStatus.value = 'error'
    emit('error', 'Error subiendo imagen. Intenta de nuevo.')
  } finally {
    subiendo.value = false
    event.target.value = ''
  }
}

// ── Video state ─────────────────────────────────────────────────────────────
function quitarVideo() {
  emit('update:videoUrl', null)
}

function seleccionarVideo(url) {
  emit('update:videoUrl', url)
  mostrarFormIA.value = false
}

// ── IA Generation ────────────────────────────────────────────────────────────
const mostrarFormIA      = ref(false)
const ideaIA             = ref('')
const modoIA             = ref('llamativo')
const duracionIA         = ref(15)
const generandoIA        = ref(false)
const estadoGeneracion   = ref('')    // '' | 'generando' | 'listo' | 'error'
const errorIA            = ref('')
const costoGenerado      = ref(null)  // USD cost of last generation

async function generarConIA() {
  if (!ideaIA.value.trim()) return
  generandoIA.value    = true
  estadoGeneracion.value = 'generando'
  errorIA.value        = ''

  try {
    const tipo   = tipoMedia.value === 'video' ? 'video' : 'imagen'
    const prompt = await contenidoStore.generarPrompt(
      ideaIA.value,
      props.publicacion.producto_id,
      modoIA.value,
    )

    const payload = {
      producto_id:     props.publicacion.producto_id,
      prompt_generado: prompt,
      tipo,
      modo:            modoIA.value,
      formato:         props.publicacion.tipo_publicacion,
      ...(tipo === 'video'  ? { duracion_video: duracionIA.value }          : {}),
      ...(tipo === 'imagen' ? { imagen_base_url: props.modelValue || null } : {}),
    }

    const contenido = await contenidoStore.generarContenido(payload)
    generandoIA.value = false

    contenidoStore.pollEstado(contenido.id, ({ estado, resultado_url, error_mensaje, costo_usd }) => {
      estadoGeneracion.value = estado
      if (estado === 'listo' && resultado_url) {
        costoGenerado.value = costo_usd ?? null
        if (tipo === 'video') {
          emit('update:videoUrl', resultado_url)
        } else {
          emit('update:modelValue', resultado_url)
          uploadStatus.value = 'done'
        }
        mostrarFormIA.value = false
        ideaIA.value        = ''
        estadoGeneracion.value = ''
      } else if (estado === 'error') {
        errorIA.value = error_mensaje || 'Error generando contenido'
      }
    })
  } catch (e) {
    estadoGeneracion.value = 'error'
    errorIA.value          = e?.response?.data?.detail || 'Error al iniciar generación'
    generandoIA.value      = false
  }
}

// ── Historial IA (filtrado por producto y tipo) ─────────────────────────────
const historialFiltrado = computed(() => {
  const tipo = tipoMedia.value === 'video' ? 'video' : 'imagen'
  return contenidoStore.contenidos.filter(c =>
    c.producto_id === props.publicacion.producto_id &&
    c.tipo        === tipo &&
    ['listo', 'aprobado', 'publicado'].includes(c.estado) &&
    c.resultado_url,
  )
})

onMounted(() => {
  contenidoStore.fetchHistorial()
})
onUnmounted(() => {
  contenidoStore.stopPolling()
})
</script>

<template>
  <section>

    <!-- ═══════════════════════════════ CAROUSEL TOGGLE ══════════════════════ -->
    <div v-if="tipoMedia === 'image'" class="flex items-center gap-2 mb-4">
      <button
        @click="modoCarrusel = false; emit('update:mediaAttachments', [])"
        :class="!modoCarrusel ? 'bg-purple-600 text-white' : 'bg-gray-700 text-gray-400 hover:text-white'"
        class="flex-1 text-sm py-1.5 rounded-xl font-medium transition-colors">
        🖼️ Imagen única
      </button>
      <button
        @click="modoCarrusel = true; emit('update:modelValue', null)"
        :class="modoCarrusel ? 'bg-purple-600 text-white' : 'bg-gray-700 text-gray-400 hover:text-white'"
        class="flex-1 text-sm py-1.5 rounded-xl font-medium transition-colors">
        🎠 Carrusel
      </button>
    </div>

    <!-- ═══════════════════════════════ CAROUSEL MODE ════════════════════════ -->
    <template v-if="tipoMedia === 'image' && modoCarrusel">
      <h3 class="text-sm font-semibold text-purple-400 uppercase tracking-wider mb-3">
        Carrusel
        <span class="text-gray-500 normal-case font-normal ml-1">
          ({{ (mediaAttachments || []).length }} item{{ (mediaAttachments || []).length !== 1 ? 's' : '' }})
          · IG: fotos + videos · FB: solo fotos
        </span>
      </h3>

      <!-- Items grid -->
      <div v-if="(mediaAttachments || []).length"
        class="grid grid-cols-4 gap-2 mb-3">
        <div v-for="(item, i) in (mediaAttachments || [])" :key="i"
          class="relative rounded-xl overflow-hidden border transition-all cursor-pointer"
          :class="carouselSeleccionado === i ? 'border-purple-500 ring-1 ring-purple-500' : 'border-gray-700'"
          style="aspect-ratio:1; background:#0f172a"
          @click="item.media_type === 'image' ? seleccionarItemCarrusel(i) : null">
          <video v-if="item.media_type === 'video'" :src="item.url" muted preload="metadata"
            class="w-full h-full object-cover"
            @loadeddata="(e) => e.target.currentTime = 0.1" />
          <img v-else :src="item.url" class="w-full h-full object-cover" />
          <span class="absolute bottom-0 left-0 right-0 text-center text-white py-0.5"
            style="font-size:9px; background:rgba(0,0,0,0.6)">
            {{ item.media_type === 'video' ? '🎬' : '🖼️' }}
          </span>
          <button @click.stop="quitarItemCarrusel(i)"
            class="absolute top-1 right-1 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
            style="font-size:10px; padding:1px 5px">✕</button>
        </div>
      </div>

      <!-- Edición IA del ítem seleccionado del carrusel -->
      <div v-if="carouselSeleccionado !== null && (mediaAttachments || [])[carouselSeleccionado]?.media_type === 'image'"
        class="mb-3 rounded-xl border border-purple-500/30 p-3 space-y-2"
        style="background:rgba(168,85,247,0.06)">
        <p class="text-xs text-purple-300 font-medium">✨ Editar imagen #{{ carouselSeleccionado + 1 }} con IA</p>
        <textarea v-model="promptEdicionCarrusel" rows="2"
          class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none"
          style="background:#1e293b"
          placeholder="Ej: Pon un fondo tecnológico azul oscuro, mejora la iluminación" />
        <button @click="editarItemCarruselConIA"
          :disabled="editandoCarrusel || !promptEdicionCarrusel.trim()"
          class="w-full py-1.5 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="(editandoCarrusel || !promptEdicionCarrusel.trim()) ? 'bg-gray-600 cursor-not-allowed' : 'bg-purple-600 hover:bg-purple-700'">
          {{ editandoCarrusel ? '⟳ Editando...' : '✨ Aplicar edición' }}
        </button>
      </div>
      <div v-else
        class="rounded-xl border-2 border-dashed border-gray-600 flex flex-col items-center justify-center py-6 mb-3"
        style="background:#0f172a">
        <span class="text-3xl mb-1">🎠</span>
        <p class="text-gray-400 text-sm">Agrega imágenes o videos</p>
      </div>

      <!-- Upload button -->
      <div class="flex gap-2 mb-3">
        <label class="flex-1 cursor-pointer">
          <span class="block text-center text-sm font-medium text-gray-300 bg-gray-700 hover:bg-gray-600 px-3 py-2 rounded-xl transition-colors"
            :class="subiendoItems ? 'opacity-50 cursor-wait' : ''">
            {{ subiendoItems ? '⟳ Subiendo...' : '📁 Subir fotos / videos' }}
          </span>
          <input type="file" accept="image/*,video/*" multiple class="hidden"
            :disabled="subiendoItems" @change="handleCarouselUpload" />
        </label>
        <button v-if="fotosProducto.length"
          @click="modoGaleria = !modoGaleria"
          :class="modoGaleria ? 'bg-purple-700 text-white' : 'bg-gray-700 hover:bg-gray-600 text-gray-300'"
          class="flex-1 text-sm px-3 py-2 rounded-xl transition-colors font-medium">
          📷 Fotos del producto
        </button>
      </div>

      <!-- Product photo gallery para carrusel -->
      <div v-if="modoGaleria && fotosProducto.length" class="mb-3">
        <p class="text-xs text-gray-500 mb-2">Toca para agregar al carrusel:</p>
        <div class="flex gap-2 overflow-x-auto pb-1">
          <button v-for="foto in fotosProducto" :key="foto.url_cloudinary"
            @click="agregarFotoProductoAlCarrusel(foto.url_cloudinary)"
            class="flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all"
            :class="(mediaAttachments||[]).some(m => m.url === foto.url_cloudinary)
              ? 'border-purple-500 opacity-50' : 'border-transparent hover:border-gray-500'"
            style="width:80px; height:80px">
            <img :src="foto.url_cloudinary" class="w-full h-full object-cover" />
          </button>
        </div>
      </div>
    </template>

    <!-- ═══════════════════════════════ IMAGE MODE ═══════════════════════════ -->
    <template v-else-if="tipoMedia === 'image'">
      <h3 class="text-sm font-semibold text-purple-400 uppercase tracking-wider mb-3">Imagen</h3>

      <!-- Preview -->
      <div v-if="modelValue" class="relative mb-3 rounded-xl overflow-hidden" style="max-height:220px">
        <img :key="currentPreviewKey" :src="modelValue" :alt="`Vista previa ${uploadStatus}`" class="w-full object-cover" style="max-height:220px" />
        <div v-if="subiendo"
          class="absolute inset-0 flex flex-col items-center justify-center gap-2 bg-black/70 backdrop-blur-sm rounded-xl"
          style="background:rgba(0,0,0,0.65)">
          <div class="w-8 h-8 border-4 border-purple-500/30 border-t-purple-500 rounded-full animate-spin mb-2"></div>
          <span class="text-white text-sm font-semibold tracking-wide">Subiendo a Cloudinary...</span>
          <span class="text-xs text-gray-300">No cierres, unos segundos</span>
        </div>
        <div v-else-if="uploadStatus === 'done'"
          class="absolute top-2 left-2 text-xs px-2 py-1 rounded-lg font-medium"
          style="background:rgba(22,163,74,0.9); color:#fff">✅ Imagen lista</div>
        <div v-else-if="uploadStatus === 'error'"
          class="absolute top-2 left-2 text-xs px-2 py-1 rounded-lg font-medium"
          style="background:rgba(220,38,38,0.9); color:#fff">❌ Error al subir</div>
        <button v-if="!subiendo" @click="quitarImagen"
          class="absolute top-2 right-2 bg-red-600 hover:bg-red-700 text-white text-xs px-2 py-1 rounded-lg transition-colors">
          Quitar
        </button>
      </div>
      <div v-else
        class="rounded-xl border-2 border-dashed border-gray-600 flex flex-col items-center justify-center py-8 mb-3"
        style="background:#0f172a">
        <span class="text-4xl mb-2">🖼️</span>
        <p class="text-gray-400 text-sm">Sin imagen</p>
      </div>

      <!-- Action buttons -->
      <div v-if="!subiendo" class="flex gap-2 mb-3">
        <button @click="modoGaleria = !modoGaleria"
          :class="modoGaleria ? 'bg-purple-700 text-white' : 'bg-gray-700 hover:bg-gray-600 text-gray-300'"
          class="flex-1 text-sm px-3 py-2 rounded-xl transition-colors font-medium">
          📷 Fotos del producto
        </button>
        <label class="flex-1 cursor-pointer">
          <span class="block text-center text-sm font-medium text-gray-300 bg-gray-700 hover:bg-gray-600 px-3 py-2 rounded-xl transition-colors">
            📁 Subir nueva imagen
          </span>
          <input type="file" accept="image/*" class="hidden" @change="handleFileUpload" />
        </label>
      </div>

      <!-- Product photo gallery -->
      <div v-if="modoGaleria && fotosProducto.length" class="mb-3">
        <p class="text-xs text-gray-500 mb-2">Elige una foto del producto:</p>
        <div class="flex gap-2 overflow-x-auto pb-1">
          <button v-for="foto in fotosProducto" :key="foto.url_cloudinary"
            @click="seleccionarImagen(foto.url_cloudinary)"
            class="flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all"
            :class="modelValue === foto.url_cloudinary ? 'border-purple-500' : 'border-transparent hover:border-gray-500'"
            style="width:80px; height:80px">
            <img :src="foto.url_cloudinary" class="w-full h-full object-cover" />
          </button>
        </div>
      </div>
      <div v-else-if="modoGaleria && !fotosProducto.length"
        class="mb-3 text-xs text-gray-500 rounded-xl px-3 py-2" style="background:#0f172a">
        Este producto no tiene fotos cargadas.
      </div>

      <!-- Edición IA imagen principal -->
      <div v-if="modelValue && !subiendo"
        class="mb-3 rounded-xl border border-purple-500/30 p-3 space-y-2"
        style="background:rgba(168,85,247,0.06)">
        <p class="text-xs text-purple-300 font-medium">✨ Editar imagen con IA</p>
        <textarea v-model="promptEdicionImagen" rows="2"
          class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none"
          style="background:#1e293b"
          placeholder="Ej: Reemplaza el fondo por uno tecnológico, mejora la iluminación" />
        <button @click="editarImagenPrincipalConIA"
          :disabled="editandoImagen || !promptEdicionImagen.trim()"
          class="w-full py-1.5 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="(editandoImagen || !promptEdicionImagen.trim()) ? 'bg-gray-600 cursor-not-allowed' : 'bg-purple-600 hover:bg-purple-700'">
          {{ editandoImagen ? '⟳ Editando...' : '✨ Aplicar edición' }}
        </button>
      </div>

      <!-- IA Image history -->
      <div v-if="historialFiltrado.length" class="mb-3">
        <p class="text-xs text-gray-500 mb-2">Imágenes generadas con IA:</p>
        <div class="flex gap-2 overflow-x-auto pb-1">
          <button v-for="c in historialFiltrado" :key="c.id"
            @click="seleccionarImagen(c.resultado_url)"
            class="flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all relative"
            :class="modelValue === c.resultado_url ? 'border-purple-500' : 'border-transparent hover:border-gray-500'"
            style="width:80px; height:80px">
            <img :src="c.resultado_url" class="w-full h-full object-cover" />
            <span class="absolute bottom-0 left-0 right-0 text-center text-white py-0.5"
              style="font-size:9px; background:rgba(0,0,0,0.6)">IA</span>
          </button>
        </div>
      </div>
    </template>

    <!-- ═══════════════════════════════ VIDEO MODE ═══════════════════════════ -->
    <template v-else>
      <h3 class="text-sm font-semibold text-purple-400 uppercase tracking-wider mb-3">Video</h3>

      <!-- Video player -->
      <div v-if="videoUrl" class="relative mb-3 rounded-xl overflow-hidden" style="background:#0f172a">
        <video :src="videoUrl" controls class="w-full rounded-xl" style="max-height:220px" />
        <button @click="quitarVideo"
          class="absolute top-2 right-2 bg-red-600 hover:bg-red-700 text-white text-xs px-2 py-1 rounded-lg transition-colors">
          Quitar
        </button>
      </div>
      <div v-else
        class="rounded-xl border-2 border-dashed border-gray-600 flex flex-col items-center justify-center py-8 mb-3"
        style="background:#0f172a">
        <span class="text-4xl mb-2">🎬</span>
        <p class="text-gray-400 text-sm">Sin video</p>
      </div>

      <!-- IA Video history -->
      <div v-if="historialFiltrado.length" class="mb-3">
        <p class="text-xs text-gray-500 mb-2">Videos generados con IA:</p>
        <div class="flex gap-2 overflow-x-auto pb-1">
          <button v-for="c in historialFiltrado" :key="c.id"
            @click="seleccionarVideo(c.resultado_url)"
            class="flex-shrink-0 rounded-xl overflow-hidden border-2 transition-all relative"
            :class="videoUrl === c.resultado_url ? 'border-purple-500' : 'border-transparent hover:border-gray-500'"
            style="width:80px; height:80px; background:#0f172a">
            <video :src="c.resultado_url" muted preload="metadata" class="w-full h-full object-cover"
              @loadeddata="(e) => e.target.currentTime = 0.1" />
            <span class="absolute bottom-0 left-0 right-0 text-center text-white py-0.5"
              style="font-size:9px; background:rgba(0,0,0,0.6)">IA</span>
          </button>
        </div>
      </div>
    </template>

    <!-- ═══════════════════════ Generar con IA (shared) ═════════════════════ -->
    <div class="rounded-xl overflow-hidden border border-gray-700" style="background:#0f172a">
      <button @click="mostrarFormIA = !mostrarFormIA"
        class="w-full flex items-center justify-between px-4 py-2.5 text-sm font-medium transition-colors"
        :class="mostrarFormIA ? 'text-purple-300' : 'text-gray-400 hover:text-white'">
        <span>✨ Generar con IA</span>
        <span class="text-xs text-gray-600">{{ mostrarFormIA ? '▲' : '▼' }}</span>
      </button>

      <div v-if="mostrarFormIA" class="px-4 pb-4 space-y-3 border-t border-gray-700">
        <div class="pt-3">
          <label class="block text-xs text-gray-500 mb-1">Descripción / idea</label>
          <textarea v-model="ideaIA" rows="2"
            class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none"
            style="background:#1e293b"
            placeholder="Ej: Fondo tecnológico, colores vibrantes..." />
        </div>

        <div class="grid gap-3" :class="tipoMedia === 'video' ? 'grid-cols-2' : 'grid-cols-1'">
          <div>
            <label class="block text-xs text-gray-500 mb-1">Estilo</label>
            <select v-model="modoIA"
              class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500"
              style="background:#1e293b">
              <option value="llamativo">🔥 Llamativo</option>
              <option value="informativo">📋 Informativo</option>
              <option value="lifestyle">✨ Lifestyle</option>
              <option value="conceptual">🎨 Conceptual</option>
            </select>
          </div>
          <div v-if="tipoMedia === 'video'">
            <label class="block text-xs text-gray-500 mb-1">Duración (seg)</label>
            <select v-model="duracionIA"
              class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500"
              style="background:#1e293b">
              <option :value="5">5s</option>
              <option :value="10">10s</option>
              <option :value="15">15s</option>
              <option :value="30">30s</option>
            </select>
          </div>
        </div>

        <div v-if="estadoGeneracion === 'generando'"
          class="flex items-center gap-2 text-sm text-purple-300 py-1">
          <span class="animate-spin inline-block">⟳</span>
          Generando con Grok... puede tardar 30–60s
        </div>
        <div v-else-if="estadoGeneracion === 'error'"
          class="text-xs text-red-400">❌ {{ errorIA }}</div>

        <button @click="generarConIA"
          :disabled="generandoIA || estadoGeneracion === 'generando' || !ideaIA.trim()"
          class="w-full py-2 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="(generandoIA || estadoGeneracion === 'generando' || !ideaIA.trim())
            ? 'bg-gray-600 cursor-not-allowed'
            : 'bg-purple-600 hover:bg-purple-700'">
          {{ generandoIA ? 'Iniciando...' : estadoGeneracion === 'generando' ? 'Generando...' : '✨ Generar' }}
        </button>
      </div>
    </div>

    <!-- Cost badge after generation -->
    <div v-if="costoGenerado !== null"
      class="mt-2 flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-xl"
      style="background:rgba(22,163,74,0.12); border:1px solid rgba(22,163,74,0.3); color:#4ade80">
      <span>💰</span>
      <span>Costo generación: <strong>${{ Number(costoGenerado).toFixed(6) }} USD</strong></span>
    </div>

  </section>
</template>
