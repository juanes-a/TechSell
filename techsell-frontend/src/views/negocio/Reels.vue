<template>
  <div>
    <!-- ═══ HEADER ═══ -->
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-white">🎬 Reels</h1>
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
          ✨ Nuevo Reel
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

    <!-- ═══ TAB: BORRADORES ═══ -->
    <div v-if="tabActual === 'borradores'">
      <div v-if="store.cargandoBorradores" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!reelsBorradores.length" class="text-center py-20">
        <div class="text-6xl mb-4">🎬</div>
        <p class="text-gray-400 text-lg">Sin borradores de reels</p>
        <p class="text-gray-500 text-sm mt-1">Los reels generados con IA aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in reelsBorradores" :key="pub.id"
          class="rounded-2xl border border-gray-700 p-4 flex gap-4"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-12 h-20 rounded-xl overflow-hidden" style="background:#0f172a">
            <VideoThumb :pub="pub" />
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1">
              <PlatBadge :plataforma="pub.plataforma" />
              <span class="text-xs px-2 py-0.5 rounded-full bg-purple-900 text-purple-200">🎬 Reel</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">{{ pub.texto_generado }}</p>
          </div>
          <div class="flex-shrink-0 flex items-start gap-1">
            <button @click="abrirEditar(pub, 'borradores')" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
            <button @click="publicarYa(pub)" class="icon-btn hover:text-green-400" title="Publicar">📤</button>
            <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview — vertical 9:16 -->
      <div v-else class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
        <div v-for="pub in reelsBorradores" :key="pub.id"
          class="rounded-2xl border border-gray-700 overflow-hidden flex flex-col"
          style="background:#1e293b">
          <div class="relative overflow-hidden" style="aspect-ratio:9/16; background:#0f172a">
            <VideoThumb :pub="pub" cover />
            <div class="absolute top-2 left-2">
              <PlatBadge :plataforma="pub.plataforma" mini />
            </div>
            <div class="absolute top-2 right-2">
              <span class="text-xs px-1.5 py-0.5 rounded-full bg-black/60 text-white">🎬</span>
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p class="text-gray-300 text-xs line-clamp-2 leading-relaxed flex-1">{{ pub.texto_generado }}</p>
            <div class="flex items-center justify-end gap-1 pt-2 border-t border-gray-700/60">
              <button @click="abrirEditar(pub, 'borradores')" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
              <button @click="publicarYa(pub)" class="icon-btn hover:text-green-400" title="Publicar">📤</button>
              <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ TAB: PROGRAMADAS ═══ -->
    <div v-else-if="tabActual === 'programadas'">
      <div v-if="store.cargandoProgramadas" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!reelsProgramados.length" class="text-center py-20">
        <div class="text-6xl mb-4">📅</div>
        <p class="text-gray-400 text-lg">Sin reels programados</p>
        <p class="text-gray-500 text-sm mt-1">Los reels con fecha programada aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in reelsProgramados" :key="pub.id"
          class="rounded-2xl border p-4 flex gap-4 transition-colors"
          :class="pub.estado === 'lista' ? 'border-purple-600 shadow shadow-purple-900/30' : 'border-gray-700'"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-12 h-20 rounded-xl overflow-hidden" style="background:#0f172a">
            <VideoThumb :pub="pub" />
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1 flex-wrap">
              <PlatBadge :plataforma="pub.plataforma" />
              <EstadoBadge :pub="pub" />
              <span v-if="pub.publicar_en" class="text-xs text-gray-400">→ {{ formatFechaCompleta(pub.publicar_en) }}</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">
              {{ pub.texto_generado || 'Texto se generará antes de publicar' }}
            </p>
            <div class="flex items-center gap-2 mt-1 flex-wrap">
              <p v-if="pub.piloto_id" class="text-xs text-gray-600">Piloto #{{ pub.piloto_id }}</p>
              <span v-if="pub.costo_usd"
                class="text-xs px-2 py-0.5 rounded-full font-medium"
                style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
                💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
              </span>
            </div>
          </div>
          <div class="flex-shrink-0 flex items-start gap-1">
            <button @click="abrirEditar(pub, 'programadas')" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
            <button @click="publicarYa(pub)" class="icon-btn hover:text-green-400" title="Publicar">📤</button>
            <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview — vertical 9:16 -->
      <div v-else class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
        <div v-for="pub in reelsProgramados" :key="pub.id"
          class="rounded-2xl overflow-hidden flex flex-col border"
          :class="pub.estado === 'lista' ? 'border-purple-600' : 'border-gray-700'"
          style="background:#1e293b">
          <div class="relative overflow-hidden" style="aspect-ratio:9/16; background:#0f172a">
            <VideoThumb :pub="pub" cover />
            <div class="absolute top-2 left-2">
              <PlatBadge :plataforma="pub.plataforma" mini />
            </div>
            <div class="absolute top-2 right-2">
              <EstadoBadge :pub="pub" />
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p v-if="pub.publicar_en" class="text-xs text-gray-500">→ {{ formatFechaCompleta(pub.publicar_en) }}</p>
            <p class="text-gray-300 text-xs line-clamp-2 leading-relaxed flex-1">
              {{ pub.texto_generado || 'Texto se generará antes de publicar' }}
            </p>
            <span v-if="pub.costo_usd" class="text-xs self-start px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
            <div class="flex items-center justify-end gap-1 pt-2 border-t border-gray-700/60">
              <button @click="abrirEditar(pub, 'programadas')" class="icon-btn hover:text-purple-400" title="Editar">✏️</button>
              <button @click="publicarYa(pub)" class="icon-btn hover:text-green-400" title="Publicar">📤</button>
              <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ TAB: PUBLICADAS ═══ -->
    <div v-else-if="tabActual === 'publicadas'">
      <div v-if="store.cargando" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!reelsPublicados.length" class="text-center py-20">
        <div class="text-6xl mb-4">🎬</div>
        <p class="text-gray-400 text-lg">No hay reels publicados aún</p>
        <p class="text-gray-500 text-sm mt-1">Los reels enviados a Facebook/Instagram aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in reelsPublicados" :key="pub.id"
          class="rounded-2xl border border-gray-700 p-4 flex gap-4"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-12 h-20 rounded-xl overflow-hidden" style="background:#0f172a">
            <VideoThumb :pub="pub" />
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1">
              <PlatBadge :plataforma="pub.plataforma" />
              <span class="text-xs px-2 py-0.5 rounded-full bg-green-900 text-green-300">✅ Publicado</span>
              <span v-if="pub.publicado_en" class="text-xs text-gray-500">{{ formatFecha(pub.publicado_en) }}</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">{{ pub.texto_generado }}</p>
            <span v-if="pub.costo_usd" class="inline-flex items-center gap-1 mt-1 text-xs px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
          </div>
          <div class="flex-shrink-0 flex items-start">
            <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview — vertical 9:16 -->
      <div v-else class="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
        <div v-for="pub in reelsPublicados" :key="pub.id"
          class="rounded-2xl border border-gray-700 overflow-hidden flex flex-col"
          style="background:#1e293b">
          <div class="relative overflow-hidden" style="aspect-ratio:9/16; background:#0f172a">
            <VideoThumb :pub="pub" cover />
            <div class="absolute top-2 left-2">
              <PlatBadge :plataforma="pub.plataforma" mini />
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p class="text-gray-300 text-xs line-clamp-2 leading-relaxed flex-1">{{ pub.texto_generado }}</p>
            <span v-if="pub.costo_usd" class="text-xs self-start px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
            <div class="flex items-center justify-between pt-2 border-t border-gray-700/60">
              <span class="text-xs text-gray-500">{{ pub.publicado_en ? formatFecha(pub.publicado_en) : '' }}</span>
              <button @click="eliminar(pub)" class="icon-btn hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ MODAL: Nuevo Reel ═══ -->
    <CrearPublicacionModal
      v-if="mostrarGenerador"
      v-model="mostrarGenerador"
      tipo="reel"
      @creada="onCreada"
    />

    <!-- ═══ EDITAR MODAL ═══ -->
    <EditarPublicacionModal
      v-if="pubEditando"
      :publicacion="pubEditando"
      :tab="tabEdicion"
      @cerrar="pubEditando = null"
      @guardado="onGuardado"
    />

    <!-- ═══ PUBLICANDO MODAL ═══ -->
    <PublicandoModal
      v-if="pubPublicando"
      ref="modalPublicando"
      :publicacion="pubPublicando"
      tipo="reel"
      @done="onPublicadoExito"
      @cerrar-error="pubPublicando = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick, defineComponent, h } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { usePublicacionesStore } from '../../stores/publicaciones'
import { useProductosStore } from '../../stores/productos'
import { useNotificacionesStore } from '../../stores/notificaciones'
import EditarPublicacionModal from '../../components/EditarPublicacionModal.vue'
import CrearPublicacionModal from '../../components/CrearPublicacionModal.vue'
import PublicandoModal from '../../components/PublicandoModal.vue'

const route  = useRoute()
const router = useRouter()
const store  = usePublicacionesStore()
const productosStore      = useProductosStore()
const notificacionesStore = useNotificacionesStore()

// ── State ──────────────────────────────────────────────────────────────────
const vistaActual      = ref('preview')   // persiste entre tabs
const mostrarGenerador = ref(false)
const pubEditando      = ref(null)
const tabEdicion       = ref('borradores')
const toast            = ref(null)

// ── Filter: only reels ────────────────────────────────────────────────────
const isReel = (p) => p.tipo_publicacion === 'reel'
const reelsPublicados  = computed(() => store.publicaciones.filter(isReel))
const reelsBorradores  = computed(() => store.borradores.filter(isReel))
const reelsProgramados = computed(() => store.programadas.filter(isReel))

// ── Tabs: Borradores → Programadas → Publicadas ───────────────────────────
const tabActual = computed(() => route.query.tab || 'borradores')

const tabs = computed(() => [
  { key: 'borradores',  label: '📝 Borradores',  count: reelsBorradores.value.length },
  { key: 'programadas', label: '📅 Programados', count: reelsProgramados.value.length },
  { key: 'publicadas',  label: '✅ Publicados',  count: reelsPublicados.value.length },
])

function cambiarTab(key) {
  router.push({ query: { tab: key } })
}

// ── Load data on tab change ────────────────────────────────────────────────
function cargarTab(tab) {
  if (tab === 'publicadas')  store.cargarPublicaciones()
  if (tab === 'borradores')  store.cargarBorradores()
  if (tab === 'programadas') store.cargarProgramadas()
}

watch(tabActual, (tab) => {
  cargarTab(tab)
  if (tab === 'borradores') {
    setTimeout(() => store.cargarBorradores(true), 1500)
  }
}, { immediate: true })

onMounted(() => {
  productosStore.cargarProductos()
  notificacionesStore.$subscribe((mutation, state) => {
    const last = state.notificaciones?.[0]
    if (last?.tipo === 'contenido_listo_revision') {
      store.cargarProgramadas()
      mostrarToast('🎨 Nuevo reel listo para revisar')
    }
  })
})

// ── Actions ────────────────────────────────────────────────────────────────
function onCreada(pub) {
  mostrarToast('✅ Reel creado en Borradores')
  if (tabActual.value !== 'borradores') cambiarTab('borradores')
}

function abrirEditar(pub, tab) {
  pubEditando.value = pub
  tabEdicion.value  = tab
}

function onGuardado() {
  mostrarToast('✅ Reel guardado')
}

const pubPublicando   = ref(null)
const modalPublicando = ref(null)

async function publicarYa(pub) {
  pubPublicando.value = pub
  await nextTick()
  try {
    const data = await store.publicarAhora(pub.id)
    modalPublicando.value?.completar(data)
  } catch (e) {
    const msg = e?.response?.data?.detail || 'Error publicando'
    modalPublicando.value?.fallar(msg)
  }
}

function onPublicadoExito() {
  pubPublicando.value = null
  store.cargarPublicaciones()
  mostrarToast('🚀 Reel publicado exitosamente')
}

async function eliminar(pub) {
  if (!confirm('¿Eliminar este reel?')) return
  try {
    await store.eliminarPublicacion(pub.id)
    mostrarToast('🗑️ Reel eliminado')
  } catch (e) {
    mostrarToast('❌ Error eliminando', 'error')
  }
}

// ── Toast ──────────────────────────────────────────────────────────────────
let toastTimer = null
function mostrarToast(msg, tipo = 'ok') {
  toast.value = { msg, tipo }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = null }, 3500)
}

// ── Formatters ─────────────────────────────────────────────────────────────
function formatFecha(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('es-CO', { day: '2-digit', month: 'short', year: 'numeric' })
}
function formatFechaCompleta(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('es-CO', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

// ── Inline sub-components ──────────────────────────────────────────────────

// VideoThumb: siempre muestra primer frame via currentTime=0.1
const VideoThumb = defineComponent({
  props: { pub: Object, cover: Boolean },
  setup(props) {
    return () => {
      const url = props.pub.imagen_url || props.pub.video_url
      const cls = props.cover
        ? 'absolute inset-0 w-full h-full object-cover'
        : 'w-full h-full object-cover'
      if (!url) {
        return h('div', {
          class: `${props.cover ? 'absolute inset-0 ' : ''}w-full h-full flex items-center justify-center text-3xl`
        }, '🎬')
      }
      // Videos: primer frame via loadeddata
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
      // Imagen (fallback para reels con thumbnail de imagen)
      return h('img', { src: url, class: cls })
    }
  }
})

// PlatBadge
const PlatBadge = defineComponent({
  props: { plataforma: String, mini: Boolean },
  setup(props) {
    return () => h('span', {
      class: `text-xs font-medium px-${props.mini ? '1.5' : '2'} py-0.5 rounded-full ` +
        (props.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300')
    }, props.plataforma === 'facebook'
      ? (props.mini ? '📘' : '📘 Facebook')
      : (props.mini ? '📸' : '📸 Instagram'))
  }
})

// EstadoBadge
const EstadoBadge = defineComponent({
  props: { pub: Object },
  setup(props) {
    return () => {
      if (props.pub.estado === 'lista') {
        return h('span', { class: 'text-xs px-1.5 py-0.5 rounded-full bg-purple-900 text-purple-300 flex items-center gap-1' }, [
          h('span', { class: 'w-1.5 h-1.5 rounded-full bg-purple-400 animate-pulse inline-block' }),
          'Lista'
        ])
      }
      return h('span', { class: 'text-xs px-1.5 py-0.5 rounded-full bg-yellow-900 text-yellow-300' }, '📅')
    }
  }
})
</script>

<style scoped>
.toast-enter-active, .toast-leave-active { transition: all 0.3s ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-12px); }
.icon-btn { color: rgb(107 114 128); font-size: 0.875rem; padding: 0.25rem 0.5rem; border-radius: 0.5rem; transition: color 0.15s; }
.line-clamp-2 { display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden; }
</style>
