<template>
  <div>
    <!-- ═══ HEADER ═══ -->
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-white">📸 Stories</h1>
      <div class="flex items-center gap-3">
        <!-- Vista toggle — siempre visible -->
        <div class="flex items-center rounded-xl border border-gray-700 overflow-hidden" style="background:#1e293b">
          <button @click="vistaActual = 'lista'"
            :class="vistaActual === 'lista' ? 'bg-purple-600 text-white' : 'text-gray-400 hover:text-white'"
            class="px-3 py-2 text-sm font-medium transition-all duration-200">
            📋 Lista
          </button>
          <button @click="vistaActual = 'preview'"
            :class="vistaActual === 'preview' ? 'bg-purple-600 text-white' : 'text-gray-400 hover:text-white'"
            class="px-3 py-2 text-sm font-medium transition-all duration-200">
            🎨 Preview
          </button>
        </div>
        <button @click="mostrarGenerador = true"
          style="background:#a855f7"
          class="hover:opacity-90 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-all">
          ✨ Nueva Story
        </button>
      </div>
    </div>

    <!-- Toast -->
    <transition name="toast">
      <div v-if="toast"
        class="fixed top-6 right-6 z-50 px-5 py-3 rounded-xl text-white text-sm font-medium shadow-2xl"
        :style="toast.tipo === 'error' ? 'background:#dc2626' : 'background:#7c3aed'">
        {{ toast.msg }}
      </div>
    </transition>

    <!-- ═══ TABS: Borradores → Programadas → Publicadas ═══ -->
    <div class="flex gap-1 mb-6 p-1 rounded-xl border border-gray-700" style="background:#1e293b; width:fit-content">
      <button v-for="t in tabs" :key="t.key"
        @click="cambiarTab(t.key)"
        :class="tabActual === t.key
          ? 'bg-purple-600 text-white shadow'
          : 'text-gray-400 hover:text-white hover:bg-gray-700'"
        class="px-5 py-2 rounded-lg text-sm font-medium transition-all duration-200">
        {{ t.label }}
        <span v-if="t.count !== null"
          class="ml-2 text-xs px-2 py-0.5 rounded-full"
          :class="tabActual === t.key ? 'bg-purple-800 text-purple-200' : 'bg-gray-700 text-gray-400'">
          {{ t.count }}
        </span>
      </button>
    </div>

    <!-- Loading -->
    <div v-if="store.cargandoStories" class="flex justify-center py-20">
      <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-pink-500"></div>
    </div>

    <!-- Empty -->
    <div v-else-if="!storiesTab.length" class="text-center py-20">
      <div class="text-6xl mb-4 animate-bounce">📸</div>
      <p class="text-gray-400 text-lg mb-2">
        {{ tabActual === 'publicadas' ? 'No hay stories publicadas' :
           tabActual === 'programadas' ? 'No hay stories programadas' :
           'No hay stories en borrador' }}
      </p>
      <p class="text-gray-500 text-sm">
        {{ tabActual === 'publicadas'
          ? 'Las stories enviadas a Instagram/Facebook aparecerán aquí'
          : 'Crea una nueva story con el botón de arriba' }}
      </p>
    </div>

    <!-- ═══ LISTA ═══ -->
    <div v-else-if="vistaActual === 'lista'" class="space-y-3">
      <div v-for="story in storiesTab" :key="story.id"
        class="rounded-2xl border p-4 flex gap-4 transition-colors"
        :class="story.estado === 'lista' ? 'border-purple-600 shadow shadow-purple-900/30' : 'border-gray-700'"
        style="background:#1e293b">
        <!-- Thumbnail vertical pequeño -->
        <div class="flex-shrink-0 rounded-xl overflow-hidden" style="width:40px; height:72px; background:#0f172a">
          <MediaThumb :story="story" />
        </div>
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-2 mb-1 flex-wrap">
            <!-- Plataforma -->
            <span class="text-xs font-medium px-2 py-0.5 rounded-full"
              :class="story.plataforma === 'instagram'
                ? 'bg-gradient-to-r from-pink-800 to-purple-800 text-pink-200'
                : 'bg-blue-900 text-blue-300'">
              {{ story.plataforma === 'instagram' ? '📸 IG' : '📘 FB' }}
            </span>
            <!-- Estado -->
            <span v-if="story.estado !== 'publicado'" class="text-xs px-2 py-0.5 rounded-full font-medium"
              :class="story.estado === 'lista' ? 'bg-purple-900 text-purple-300' :
                      story.estado === 'programada' ? 'bg-yellow-900 text-yellow-300' :
                      'bg-gray-700 text-gray-300'">
              {{ story.estado === 'lista' ? '🔵 Lista' :
                 story.estado === 'programada' ? '📅 Programada' : '📝 Borrador' }}
            </span>
            <span v-else class="text-xs px-2 py-0.5 rounded-full bg-green-900 text-green-300">✅ Publicado</span>
            <!-- Video badge -->
            <span v-if="isVideo(story)" class="text-xs px-1.5 py-0.5 rounded-full bg-black/40 text-gray-300">🎬 Video</span>
            <!-- Fecha -->
            <span v-if="story.publicado_en || story.publicar_en" class="text-xs text-gray-500">
              {{ story.publicado_en ? formatFecha(story.publicado_en) : '→ ' + formatFecha(story.publicar_en) }}
            </span>
          </div>
          <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">{{ story.texto_generado || '—' }}</p>
          <span v-if="story.costo_usd" class="inline-flex items-center gap-1 mt-1 text-xs px-2 py-0.5 rounded-full font-medium self-start"
            style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
            💰 ${{ Number(story.costo_usd).toFixed(4) }} USD
          </span>
        </div>
        <div class="flex-shrink-0 flex items-start gap-1">
          <button v-if="story.estado !== 'publicado'"
            @click="abrirEditar(story)" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
          <button v-if="story.estado !== 'publicado'"
            @click="publicarYa(story)" class="icon-btn hover:text-green-400" title="Publicar">📤</button>
          <button @click="eliminar(story)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
        </div>
      </div>
    </div>

    <!-- ═══ PREVIEW — vertical 9:16 ═══ -->
    <div v-else class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
      <div v-for="story in storiesTab" :key="story.id"
        class="rounded-2xl border border-gray-700 overflow-hidden flex flex-col group"
        style="background:#1e293b">
        <!-- 9:16 preview -->
        <div class="relative overflow-hidden group-hover:brightness-105 transition-all"
          style="aspect-ratio:9/16; background:linear-gradient(135deg,#4a1942,#1e1040)">
          <MediaThumb :story="story" cover />

          <!-- Video badge -->
          <div v-if="isVideo(story)" class="absolute top-2 left-2">
            <span class="px-1.5 py-0.5 rounded-full text-xs font-bold shadow"
              style="background:rgba(0,0,0,0.6); color:white">🎬</span>
          </div>

          <!-- Story badge -->
          <div class="absolute top-2 right-2">
            <span class="px-2 py-0.5 rounded-full text-xs font-bold shadow-lg"
              style="background:linear-gradient(135deg,#ec4899,#db2777); color:white">Story</span>
          </div>

          <!-- Estado badge (no publicadas) -->
          <div v-if="story.estado !== 'publicado'" class="absolute bottom-2 left-2">
            <span class="text-xs px-2 py-0.5 rounded-full font-medium shadow"
              :class="story.estado === 'lista' || story.estado === 'programada'
                ? 'bg-yellow-900 text-yellow-300'
                : 'bg-gray-800 text-gray-300'">
              {{ story.estado === 'lista' ? '🔵 Lista' :
                 story.estado === 'programada' ? '📅' : '📝' }}
            </span>
          </div>

          <!-- Plataforma badge -->
          <div class="absolute bottom-2 right-2">
            <span class="text-xs font-medium px-2 py-0.5 rounded-full shadow-lg"
              :class="story.plataforma === 'instagram'
                ? 'bg-gradient-to-r from-pink-500 to-purple-500 text-white'
                : 'bg-blue-900 text-blue-300'">
              {{ story.plataforma === 'instagram' ? '📸 IG' : '📘 FB' }}
            </span>
          </div>
        </div>

        <!-- Footer -->
        <div class="p-3 flex-1 flex flex-col gap-2">
          <p v-if="story.publicado_en || story.publicar_en" class="text-xs text-gray-500">
            {{ story.publicado_en ? formatFecha(story.publicado_en) : '→ ' + formatFecha(story.publicar_en) }}
          </p>
          <p class="text-gray-400 text-xs line-clamp-2 leading-relaxed flex-1">
            {{ story.texto_generado || '—' }}
          </p>
          <span v-if="story.costo_usd" class="text-xs self-start px-2 py-0.5 rounded-full font-medium"
            style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
            💰 ${{ Number(story.costo_usd).toFixed(4) }} USD
          </span>
          <div class="flex items-center gap-1 mt-auto pt-2 border-t border-gray-700/50">
            <button v-if="story.estado !== 'publicado'"
              @click="publicarYa(story)"
              class="flex-1 py-1.5 px-2 text-xs font-semibold rounded-lg bg-green-900 hover:bg-green-800 text-green-200 transition-all">
              📤 Publicar
            </button>
            <span v-else class="flex-1 py-1.5 text-xs font-semibold rounded-lg bg-green-900/40 text-green-400 text-center">
              ✅ Publicado
            </span>
            <button v-if="story.estado !== 'publicado'"
              @click="abrirEditar(story)" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
            <button @click="eliminar(story)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ MODAL: Editar Story ═══ -->
    <EditarPublicacionModal
      v-if="storyEditando"
      :publicacion="storyEditando"
      :tab="tabActual"
      @cerrar="storyEditando = null"
      @guardado="onGuardado"
    />

    <!-- ═══ MODAL: Nueva Story ═══ -->
    <CrearPublicacionModal
      v-if="mostrarGenerador"
      v-model="mostrarGenerador"
      tipo="story"
      @creada="onCreada"
    />

    <!-- ═══ PUBLICANDO MODAL ═══ -->
    <PublicandoModal
      v-if="pubPublicando"
      ref="modalPublicando"
      :publicacion="pubPublicando"
      tipo="story"
      @done="onPublicadoExito"
      @cerrar-error="pubPublicando = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, defineComponent, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { usePublicacionesStore } from '../../stores/publicaciones'
import { useProductosStore } from '../../stores/productos'
import EditarPublicacionModal from '../../components/EditarPublicacionModal.vue'
import CrearPublicacionModal from '../../components/CrearPublicacionModal.vue'
import PublicandoModal from '../../components/PublicandoModal.vue'

const route  = useRoute()
const router = useRouter()
const store  = usePublicacionesStore()
const productosStore   = useProductosStore()

const mostrarGenerador = ref(false)
const toast            = ref(null)
const vistaActual      = ref('preview')   // persiste entre tabs
const storyEditando    = ref(null)

// ── Tabs: Borradores → Programadas → Publicadas ───────────────────────────
const tabActual = computed(() => route.query.tab || 'borradores')

const storiesPublicadas  = computed(() => store.stories.filter(s => s.estado === 'publicado'))
const storiesBorradores  = computed(() => store.stories.filter(s => s.estado === 'borrador'))
const storiesProgramadas = computed(() => store.stories.filter(s =>
  s.estado === 'lista' || s.estado === 'programada'
))

const storiesTab = computed(() => {
  if (tabActual.value === 'publicadas')  return storiesPublicadas.value
  if (tabActual.value === 'programadas') return storiesProgramadas.value
  return storiesBorradores.value
})

const tabs = computed(() => [
  { key: 'borradores',  label: '📝 Borradores',  count: storiesBorradores.value.length },
  { key: 'programadas', label: '📅 Programadas', count: storiesProgramadas.value.length },
  { key: 'publicadas',  label: '✅ Publicadas',  count: storiesPublicadas.value.length },
])

function cambiarTab(key) {
  router.push({ query: { tab: key } })
}

// ── Helpers ────────────────────────────────────────────────────────────────
function isVideo(story) {
  const url = story.imagen_url || story.video_url || ''
  return url.endsWith('.mp4') || url.includes('/video') || story.tipo_publicacion === 'reel'
}

// ── Data load ──────────────────────────────────────────────────────────────
onMounted(() => {
  store.cargarStories()
  productosStore.cargarProductos()
})

// ── Actions ────────────────────────────────────────────────────────────────
function onCreada(pub) {
  mostrarToast('✅ Story creada en Borradores')
  store.cargarStories()
}

function abrirEditar(story) {
  storyEditando.value = story
}

function onGuardado() {
  mostrarToast('✅ Story guardada')
  store.cargarStories()
}

const pubPublicando   = ref(null)
const modalPublicando = ref(null)

async function publicarYa(story) {
  pubPublicando.value = story
  await nextTick()
  try {
    const data = await store.publicarAhora(story.id)
    modalPublicando.value?.completar(data)
  } catch (e) {
    const msg = e?.response?.data?.detail || 'Error publicando'
    modalPublicando.value?.fallar(msg)
  }
}

function onPublicadoExito() {
  pubPublicando.value = null
  store.cargarStories()
  mostrarToast('🚀 Story publicada exitosamente')
}

async function eliminar(story) {
  if (!confirm('¿Eliminar esta story?')) return
  try {
    await store.eliminarPublicacion(story.id)
    mostrarToast('🗑️ Story eliminada')
  } catch (e) {
    mostrarToast('❌ Error eliminando', 'error')
  }
}

// ── Toast / formatters ────────────────────────────────────────────────────
let toastTimer = null
function mostrarToast(msg, tipo = 'ok') {
  toast.value = { msg, tipo }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = null }, 3500)
}

function formatFecha(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('es-CO', {
    day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit',
  })
}

// ── MediaThumb: img o video con primer frame ──────────────────────────────
const MediaThumb = defineComponent({
  props: { story: Object, cover: Boolean },
  setup(props) {
    return () => {
      const url = props.story.imagen_url || props.story.video_url
      const cls = props.cover
        ? 'absolute inset-0 w-full h-full object-cover'
        : 'w-full h-full object-cover'
      if (!url) {
        return h('div', {
          class: `${props.cover ? 'absolute inset-0 ' : ''}w-full h-full flex items-center justify-center text-3xl`
        }, '📸')
      }
      if (url.endsWith('.mp4') || url.includes('/video')) {
        return h('video', {
          src: url,
          preload: 'metadata',
          muted: true,
          playsinline: true,
          class: cls,
          onLoadeddata: (e) => { e.target.currentTime = 0.1 },
        })
      }
      return h('img', { src: url, class: cls })
    }
  }
})
</script>

<style scoped>
.toast-enter-active, .toast-leave-active { transition: opacity 0.3s, transform 0.3s; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateX(100%); }
.icon-btn { color: rgb(107 114 128); font-size: 0.875rem; padding: 0.25rem 0.5rem; border-radius: 0.5rem; transition: color 0.15s; }
.line-clamp-2 { display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden; }
</style>
