<script setup>
import { ref, reactive, computed } from 'vue'
import { usePublicacionesStore } from '../stores/publicaciones'
import { useProductosStore } from '../stores/productos'
import MediaEditor from './MediaEditor.vue'
import TextEditor from './TextEditor.vue'

const props = defineProps({
  publicacion: { type: Object, required: true },
  tab:         { type: String, default: 'borradores' },
})
const emit = defineEmits(['cerrar', 'guardado'])

const pubStore       = usePublicacionesStore()
const productosStore = useProductosStore()

const guardando = ref(false)
const errorMsg  = ref('')

// ── Product & photos ────────────────────────────────────────────────────────
const producto      = computed(() => productosStore.productos.find(p => p.id === props.publicacion.producto_id))
const fotosProducto = computed(() => producto.value?.fotos || [])

// ── Media URLs ──────────────────────────────────────────────────────────────
function resolveInitialImagenUrl() {
  const stored = props.publicacion.imagen_url
  if (stored?.startsWith('https://res.cloudinary.com')) return stored
  const principal = producto.value?.foto_principal
  if (principal?.startsWith('https://res.cloudinary.com')) return principal
  const primera = fotosProducto.value[0]?.url_cloudinary
  if (primera?.startsWith('https://res.cloudinary.com')) return primera
  return null
}

const imagenUrl        = ref(resolveInitialImagenUrl())
const videoUrl         = ref(props.publicacion.video_url || null)
const mediaAttachments = ref(props.publicacion.media_attachments ? [...props.publicacion.media_attachments] : [])

// ── Form ────────────────────────────────────────────────────────────────────
const mostrarConfig = computed(() => props.tab === 'programadas')

function toLocalInput(isoStr) {
  if (!isoStr) return ''
  const d   = new Date(isoStr)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

const form = reactive({
  texto_generado:    props.publicacion.texto_generado || '',
  plataforma:        props.publicacion.plataforma || 'facebook',
  publicar_en_local: toLocalInput(props.publicacion.publicar_en),
})

// ── Save ────────────────────────────────────────────────────────────────────
async function guardar() {
  errorMsg.value  = ''
  guardando.value = true
  try {
    // Guard: never send blob URLs to backend
    if (imagenUrl.value?.startsWith('blob:')) {
      errorMsg.value = 'La imagen aún se está subiendo. Espera un momento.'
      return
    }

    const payload = {
      texto_generado:    form.texto_generado || null,
      imagen_url:        mediaAttachments.value.length ? null : (imagenUrl.value || null),
      video_url:         mediaAttachments.value.length ? null : (videoUrl.value  || null),
      media_attachments: mediaAttachments.value.length ? mediaAttachments.value : null,
    }
    if (mostrarConfig.value) {
      payload.plataforma = form.plataforma
      if (form.publicar_en_local) {
        payload.publicar_en = new Date(form.publicar_en_local).toISOString()
      }
    }
    const updated = await pubStore.actualizarPublicacion(props.publicacion.id, payload)
    emit('guardado', updated)
    emit('cerrar')
  } catch (e) {
    errorMsg.value = e?.response?.data?.detail || 'Error guardando publicación'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <div class="fixed inset-0 z-50 flex items-center justify-center p-4" style="background:rgba(0,0,0,0.7)">
    <div class="rounded-2xl border border-gray-700 w-full max-w-2xl max-h-[90vh] flex flex-col"
         style="background:#1e293b">

      <!-- Header -->
      <div class="flex items-center justify-between px-6 py-4 border-b border-gray-700">
        <h2 class="text-lg font-bold text-white">✏️ Editar Publicación</h2>
        <button @click="$emit('cerrar')" class="text-gray-400 hover:text-white text-xl leading-none">✕</button>
      </div>

      <!-- Body -->
      <div class="overflow-y-auto flex-1 px-6 py-5 space-y-6">

        <!-- Media (post → image gallery+upload, reel → video player+historial, story → auto-detect) -->
        <MediaEditor
          :publicacion="publicacion"
          :model-value="imagenUrl"
          :video-url="videoUrl"
          :fotos-producto="fotosProducto"
          :media-attachments="mediaAttachments"
          @update:model-value="imagenUrl = $event"
          @update:video-url="videoUrl = $event"
          @update:media-attachments="mediaAttachments = $event"
          @error="errorMsg = $event"
        />

        <!-- Texto con regeneración IA -->
        <TextEditor
          :publicacion-id="publicacion.id"
          v-model="form.texto_generado"
        />

        <!-- Configuración (solo tab programadas) -->
        <section v-if="mostrarConfig">
          <h3 class="text-sm font-semibold text-purple-400 uppercase tracking-wider mb-3">Configuración</h3>
          <div class="grid grid-cols-2 gap-4">
            <div>
              <label class="block text-xs text-gray-400 mb-1">Plataforma</label>
              <select v-model="form.plataforma"
                class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500"
                style="background:#0f172a">
                <option value="facebook">Facebook</option>
                <option value="instagram">Instagram</option>
              </select>
            </div>
            <div>
              <label class="block text-xs text-gray-400 mb-1">Publicar el</label>
              <input type="datetime-local" v-model="form.publicar_en_local"
                class="w-full text-sm text-white rounded-xl px-3 py-2 border border-gray-600 focus:outline-none focus:border-purple-500"
                style="background:#0f172a" />
            </div>
          </div>
        </section>

        <!-- Error -->
        <p v-if="errorMsg" class="text-sm text-red-400 bg-red-950/40 border border-red-800 rounded-xl px-4 py-2">
          ❌ {{ errorMsg }}
        </p>

      </div>

      <!-- Footer -->
      <div class="flex justify-end gap-3 px-6 py-4 border-t border-gray-700">
        <button @click="$emit('cerrar')"
          class="px-4 py-2 text-sm text-gray-300 hover:text-white bg-gray-700 hover:bg-gray-600 rounded-xl transition-colors">
          Cancelar
        </button>
        <button @click="guardar" :disabled="guardando"
          class="px-5 py-2 text-sm font-semibold text-white rounded-xl transition-colors"
          :class="guardando ? 'bg-gray-600 cursor-not-allowed' : 'bg-purple-600 hover:bg-purple-700'"
          style="min-width:120px">
          {{ guardando ? 'Guardando...' : '💾 Guardar' }}
        </button>
      </div>

    </div>
  </div>
</template>
