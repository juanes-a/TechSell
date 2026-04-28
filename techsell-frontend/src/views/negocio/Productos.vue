<script setup>
import { ref, computed, onMounted } from 'vue'
import { useProductosStore } from '../../stores/productos'
import { useCategoriasStore } from '../../stores/categorias'
import { usePublicacionesStore } from '../../stores/publicaciones'
import AutomatizarContenidoModal from '../../components/AutomatizarContenidoModal.vue'
import api from '../../api/index'

const store    = useProductosStore()
const catStore = useCategoriasStore()
const pubStore = usePublicacionesStore()

// ── Automatizar ─────────────────────────────────────────────────
const mostrarAutomatizar = ref(false)
const productoAutomatizar = ref(null)

function abrirAutomatizar(producto) {
  productoAutomatizar.value = producto
  mostrarAutomatizar.value = true
}

const EMOJIS_TECH = [
  '💻','🖥️','📱','⌨️','🖱️','🖨️','📷','📸',
  '🎮','🕹️','📺','📻','🔋','💾','💿','📀',
  '🖲️','⌚','📡','🔌','💡','🔦','📟','☎️',
  '📠','🎧','🎤','🔭','🔬','🧲','🎯','📦',
]

// ── Filtros ─────────────────────────────────────────────────
const busqueda        = ref('')
const filtroCategoria = ref('')
const filtroEstado    = ref('')
const orden           = ref('')

const productosFiltrados = computed(() => {
  let lista = Array.isArray(store.productos) ? store.productos : []
  if (busqueda.value.trim())
    lista = lista.filter(p => (p?.nombre || '').toLowerCase().includes(busqueda.value.toLowerCase()))
  if (filtroCategoria.value)
    lista = lista.filter(p => p?.categoria_id == filtroCategoria.value)
  if (filtroEstado.value)
    lista = lista.filter(p => p?.estado === filtroEstado.value)
  if (orden.value === 'precio_asc')
    lista = [...lista].sort((a, b) => Number(a?.precio || 0) - Number(b?.precio || 0))
  else if (orden.value === 'precio_desc')
    lista = [...lista].sort((a, b) => Number(b?.precio || 0) - Number(a?.precio || 0))
  else if (orden.value === 'reciente')
    lista = [...lista].sort((a, b) => new Date(b?.creado_en || 0) - new Date(a?.creado_en || 0))
  return lista
})

// ── Formulario producto ─────────────────────────────────────
const mostrarFormulario  = ref(false)
const modoEdicion        = ref(false)
const productoEditandoId = ref(null)
const guardando          = ref(false)
const errorGuardar       = ref('')

const fotosArchivos     = ref([])

const fotosPreviewUrls  = ref([])

const formVacio = () => ({
  nombre: '', categoria_id: null, marca: '', modelo: '',
  precio: '', precio_negociable: false, precio_minimo: '',
  descripcion_tecnica: '', estado: 'disponible',
})
const form = ref(formVacio())

// ── Foto ────────────────────────────────────────────────────
const fotoArchivo     = ref(null)
const fotoPreview     = ref(null)
const fotoEsExistente = ref(false)

function seleccionarFoto(e) {
  const file = e.target.files[0]
  if (!file) return
  limpiarFoto()
  fotoArchivo.value     = file
  fotoPreview.value     = URL.createObjectURL(file)
  fotoEsExistente.value = false
}

function limpiarFoto() {
  if (fotoPreview.value && !fotoEsExistente.value) URL.revokeObjectURL(fotoPreview.value)
  fotoArchivo.value     = null
  fotoPreview.value     = null
  fotoEsExistente.value = false
}

function limpiarFotos() {
  (fotosPreviewUrls.value || []).forEach(url => URL.revokeObjectURL(url))
  fotosArchivos.value = []
  fotosPreviewUrls.value = []
}

function seleccionarFotos(e) {
  const nuevos = Array.from(e.target.files)
  for(let file of nuevos) {
    if ((fotosArchivos.value || []).length >= 10) {
      alert('Máximo 10 fotos')
      break
    }
    if (file.size > 10 * 1024 * 1024) {
      alert(`Foto muy grande: ${file.name} (${(file.size / 1024 / 1024).toFixed(1)}MB)`)
      continue
    }
    fotosArchivos.value.push(file)
    fotosPreviewUrls.value.push(URL.createObjectURL(file))
  }
}

function removerFoto(index) {
  URL.revokeObjectURL(fotosPreviewUrls.value[index])
  fotosArchivos.value.splice(index, 1)
  fotosPreviewUrls.value.splice(index, 1)
}

// ── Mini modal categoría ─────────────────────────────────────
const mostrarCatModal = ref(false)
const guardandoCat    = ref(false)
const nuevaCat        = ref({ nombre: '', emoji: '📦' })

async function crearCategoria() {
  if (!nuevaCat.value.nombre.trim()) return
  guardandoCat.value = true
  try {
    const cat = await catStore.crearCategoria(nuevaCat.value)
    form.value.categoria_id = cat.id
    mostrarCatModal.value   = false
    nuevaCat.value = { nombre: '', emoji: '📦' }
  } finally {
    guardandoCat.value = false
  }
}

// ── Modal generador publicación ─────────────────────────────
const mostrarGenerador = ref(false)
const productoGenerador = ref(null)
const formatosGenerador = ref([])
const errorGenerador = ref('')

function abrirGenerador(producto) {
  productoGenerador.value = producto || null
  formatosGenerador.value = ['post']
  errorGenerador.value = ''
  mostrarGenerador.value = true
}

function toggleFormatoGenerador(formato) {
  if (formatosGenerador.value.includes(formato)) {
    formatosGenerador.value = formatosGenerador.value.filter(item => item !== formato)
    return
  }
  formatosGenerador.value = [...formatosGenerador.value, formato]
}

async function generar() {
  if (!productoGenerador.value?.id) return
  if (formatosGenerador.value.length === 0) {
    errorGenerador.value = 'Selecciona al menos un tipo de contenido.'
    return
  }

  errorGenerador.value = ''
  try {
    const generadas = await pubStore.generarContenidoProducto(
      productoGenerador.value.id,
      formatosGenerador.value
    )
    mostrarGenerador.value = false
    alert(`Se generaron ${generadas.length} borrador(es) para revisar.`)
  } catch (e) {
    errorGenerador.value = e.response?.data?.detail || 'No se pudo generar el contenido.'
  }
}

// ── CRUD ────────────────────────────────────────────────────
onMounted(async () => {
  try {
    await store.refresh()
    await catStore.cargarCategorias()
  } catch (e) {
    console.error('onMounted error:', e)
  }
})

function abrirModalNuevo() {
  modoEdicion.value        = false
  productoEditandoId.value = null
  form.value               = formVacio()
  limpiarFoto()
  limpiarFotos()
  errorGuardar.value      = ''
  mostrarFormulario.value = true
}

function abrirModalEditar(producto) {
  modoEdicion.value        = true
  productoEditandoId.value = producto?.id || null
  form.value = {
    nombre:              producto?.nombre || '',
    categoria_id:        producto?.categoria_id ?? null,
    marca:               producto?.marca ?? '',
    modelo:              producto?.modelo ?? '',
    precio:              producto?.precio || '',
    precio_negociable:   producto?.precio_negociable || false,
    precio_minimo:       producto?.precio_minimo ?? '',
    descripcion_tecnica: producto?.descripcion_tecnica ?? '',
    estado:              producto?.estado || 'disponible',
  }
  const fotoUrl = getFotoUrl(producto)
  if (fotoUrl) {
    fotoPreview.value     = fotoUrl
    fotoEsExistente.value = true
  } else {
    limpiarFoto()
  }
  errorGuardar.value      = ''
  mostrarFormulario.value = true
}

function cerrarModal() {
  mostrarFormulario.value = false
  limpiarFoto()
  limpiarFotos()
}

async function subirFoto(productoId) {
  if (!fotoArchivo.value) return
  const fd = new FormData()
  fd.append('archivo', fotoArchivo.value)
  fd.append('es_principal', 'true')
  const { data } = await api.post(`/productos/${productoId}/fotos`, fd,
    { headers: { 'Content-Type': 'multipart/form-data' } })
  const p = store.productos.find(p => p.id === productoId)
  if (p) p.foto_principal = data.url_cloudinary
}

async function guardar() {
  if (!form.value.nombre || !form.value.precio) return
  guardando.value    = true
  errorGuardar.value = ''
  const payload = {
    ...form.value,
    precio:       Number(form.value.precio),
    precio_minimo: form.value.precio_negociable && form.value.precio_minimo
      ? Number(form.value.precio_minimo) : null,
  }
  try {
    if (modoEdicion.value && productoEditandoId.value) {
      await store.actualizarProducto(productoEditandoId.value, payload)
      await subirFoto(productoEditandoId.value)
    } else {
      const nuevo = await store.crearProducto(payload, fotosArchivos.value)
    }
    cerrarModal()
  } catch (e) {
    errorGuardar.value = e.response?.data?.detail ?? 'Error al guardar el producto'
  } finally {
    guardando.value = false
  }
}

async function eliminar(id) {
  if (!id || !confirm('¿Eliminar este producto?')) return
  await store.eliminarProducto(id)
}

// ── Helpers ─────────────────────────────────────────────────
function formatPrecio(p) { 
  return p ? Number(p).toLocaleString('es-CO') : '$0' 
}

function handleImageError(event) {
  console.warn('⚠️ Error cargando imagen:', event.target.src)
  event.target.style.display = 'none'
}

function getFotoUrl(producto) {
  if (!producto) return null

  if (producto.foto_principal) return producto.foto_principal

  if (!producto.fotos || !Array.isArray(producto.fotos) || producto.fotos.length === 0) return null

  const principal = producto.fotos.find(f => f?.es_principal)
  return principal?.url_cloudinary || producto.fotos[0]?.url_cloudinary || null
}

const ESTADO_MAP = {
  disponible: { label: 'Disponible', cls: 'badge-disponible', pulse: true },
  reservado:  { label: 'Reservado',  cls: 'badge-reservado',  pulse: false },
  vendido:    { label: 'Vendido',    cls: 'badge-vendido',    pulse: false },
  pausado:    { label: 'Pausado',    cls: 'badge-pausado',    pulse: false },
}
</script>

<template>
  <div>
    <!-- ── Header ──────────────────────────────────────────────── -->
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-2xl font-bold text-white mb-1">Productos</h1>
        <div class="flex flex-wrap items-center gap-2 text-sm mb-1">
          <span class="text-gray-400">{{ Array.isArray(store.productos) ? store.productos.length : 0 }} productos</span>
          <span v-if="store.apiStatus !== 'unknown'" 
            :class="{
              'badge-api-ok': store.apiStatus === 'ok',
              'badge-api-empty': store.apiStatus === 'empty',
              'badge-api-error': store.apiStatus === 'error' || store.apiStatus === 'noauth'
            }">
            {{ {
              ok: '✅ API OK',
              empty: '📦 Vacío',
              error: '❌ Error',
              noauth: '🔐 Login'
            }[store.apiStatus] || store.apiStatus }}
          </span>
          <span v-if="store.ultimaRespuesta" class="text-xs text-gray-500">
            ({{ store.ultimaRespuesta.count }} @ {{ new Date(store.ultimaRespuesta.timestamp).toLocaleTimeString() }})
          </span>
        </div>
        <button v-if="store.error" @click="store.refresh()" class="text-xs underline text-red-400 hover:text-red-300">
          🔄 Reintentar carga
        </button>
      </div>
      <button @click="abrirModalNuevo" class="btn-primary">
        + Agregar producto
      </button>
    </div>

    <!-- ── Filtros tipo chips ──────────────────────────────────── -->
    <div class="flex flex-wrap gap-2 mb-5">
      <div class="search-wrap">
        <span class="search-icon">🔍</span>
        <input v-model="busqueda" placeholder="Buscar producto..."
          class="search-input" />
      </div>

      <select v-model="filtroCategoria" class="chip-select">
        <option value="">📂 Categoría</option>
        <option v-for="c in catStore.categorias" :key="c.id" :value="c.id">
          {{ c.emoji }} {{ c.nombre }}
        </option>
      </select>

      <select v-model="filtroEstado" class="chip-select">
        <option value="">🔘 Estado</option>
        <option value="disponible">✅ Disponible</option>
        <option value="reservado">🕐 Reservado</option>
        <option value="vendido">✔ Vendido</option>
        <option value="pausado">⏸ Pausado</option>
      </select>

      <select v-model="orden" class="chip-select">
        <option value="">↕ Ordenar</option>
        <option value="reciente">🕐 Más reciente</option>
        <option value="precio_asc">💰 Menor precio</option>
        <option value="precio_desc">💎 Mayor precio</option>
      </select>

      <button v-if="busqueda || filtroCategoria || filtroEstado || orden"
        @click="busqueda = ''; filtroCategoria = ''; filtroEstado = ''; orden = ''"
        class="chip-select text-purple-400 hover:text-purple-300">
        ✕ Limpiar
      </button>
    </div>

    <!-- ── Lista ───────────────────────────────────────────────── -->
    <div v-if="store.cargando" class="text-center py-16 text-gray-500">
      <div class="text-4xl mb-3">⏳</div>Cargando productos...
    </div>

    <div v-else-if="store.error" class="text-center py-16 text-red-400">
      <div class="text-4xl mb-3">⚠️</div>
      <p class="mb-3">{{ store.error }}</p>
      <div class="flex flex-col sm:flex-row gap-2 justify-center items-center">
        <button @click="store.refresh()" class="btn-primary px-6 py-2 text-sm">
          🔄 Reintentar
        </button>
        <button @click="abrirModalNuevo" class="btn-secondary px-6 py-2 text-sm">
          + Nuevo producto
        </button>
      </div>
    </div>

    <div v-else class="producto-list">
      <div v-if="productosFiltrados.length === 0" class="text-center py-16 text-gray-500">
        <div class="text-5xl mb-3">{{ store.productos.length === 0 ? '📦' : '🔍' }}</div>
        <p class="font-medium text-gray-400">
          {{ store.productos.length === 0 ? 'Aún no tienes productos' : 'Sin resultados' }}
        </p>
        <p class="text-sm mt-1">
          {{ store.productos.length === 0 ? 'Agrega tu primer producto con el botón de arriba' : 'Prueba ajustando los filtros' }}
        </p>
      </div>

      <div v-for="producto in productosFiltrados" :key="producto.id" class="producto-row group">

        <!-- Thumbnail -->
        <div class="thumbnail">
          <img v-if="getFotoUrl(producto)"
            :src="getFotoUrl(producto)" :alt="producto.nombre || 'Producto'"
            @error="handleImageError"
            class="w-full h-full object-cover" />
          <span v-else class="text-2xl">{{ producto.categoria_obj?.emoji ?? '📦' }}</span>
        </div>

        <!-- Info principal -->
        <div class="flex-1 min-w-0">
          <div class="text-white font-semibold text-base leading-snug truncate">
            {{ producto.nombre || 'Sin nombre' }}
          </div>
          <div class="text-gray-500 text-xs mt-0.5">
            <span v-if="producto.categoria_obj" class="text-gray-400">
              {{ producto.categoria_obj.emoji }} {{ producto.categoria_obj.nombre || 'Sin categoría' }}
            </span>
            <span v-if="producto.marca" class="text-gray-600">
              {{ producto.categoria_obj ? ' · ' : '' }}{{ producto.marca }}
              <span v-if="producto.modelo"> {{ producto.modelo }}</span>
            </span>
          </div>
        </div>

        <!-- Precio -->
        <div class="text-right shrink-0 hidden sm:block">
          <div class="text-white font-bold text-base">${{ formatPrecio(producto.precio) }}</div>
          <div class="text-xs mt-0.5"
            :class="producto.precio_negociable ? 'text-purple-400' : 'text-gray-600'">
            {{ producto.precio_negociable
              ? (producto.precio_minimo ? `Mín $${formatPrecio(producto.precio_minimo)}` : 'Negociable')
              : 'Precio fijo' }}
          </div>
        </div>

        <!-- Badge estado -->
        <div class="shrink-0">
          <span :class="ESTADO_MAP[producto.estado]?.cls || 'badge-pausado'" class="badge">
            <span v-if="ESTADO_MAP[producto.estado]?.pulse" class="pulse-dot"></span>
            {{ ESTADO_MAP[producto.estado]?.label ?? (producto.estado || 'Desconocido') }}
          </span>
        </div>

        <!-- Acciones hover -->
        <div class="flex items-center gap-2 shrink-0">
          <button @click="abrirAutomatizar(producto)"
            class="action-btn opacity-0 group-hover:opacity-100 text-white hover:bg-gradient-to-r hover:from-purple-600 hover:to-purple-500"
            title="Automatizar contenido">
            🤖
          </button>
          <button @click="abrirGenerador(producto)"
            class="generate-btn">
            ✨ Generar contenido
          </button>
          <button @click="abrirModalEditar(producto)"
            class="action-btn opacity-0 group-hover:opacity-100 text-gray-400 hover:text-white hover:bg-white/10">
            ✏️
          </button>
          <button @click="eliminar(producto.id)"
            class="action-btn text-gray-600 hover:text-red-400 hover:bg-red-500/10">
            🗑️
          </button>
        </div>
      </div>
    </div>

    <!-- ══ Modal Producto ═══════════════════════════════════════ -->
    <div v-if="mostrarFormulario" class="modal-overlay" @click.self="cerrarModal">
      <div class="modal-card max-w-2xl max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between mb-6 pb-4 border-b border-gray-700">
          <h2 class="text-2xl font-bold text-white">
            {{ modoEdicion ? 'Editar producto' : 'Nuevo producto' }}
          </h2>
          <button @click="cerrarModal" class="text-gray-400 hover:text-white p-1 -m-1 rounded-lg transition-colors">
            ✕
          </button>
        </div>

        <div class="space-y-6">
          <!-- Nombre -->
          <div>
            <label class="field-label">Nombre del producto *</label>
            <input v-model="form.nombre" placeholder="Ej: MacBook Pro 14&quot;" class="field mb-3" />

            <div class="flex gap-2">
              <select v-model="form.categoria_id" class="field flex-1">
                <option :value="null">Sin categoría</option>
                <option v-if="catStore.categorias.length === 0" disabled>Agrega tu primera categoría →</option>
                <option v-for="c in catStore.categorias" :key="c.id" :value="c.id">
                  {{ c.emoji }} {{ c.nombre }}
                </option>
              </select>
              <button @click="mostrarCatModal = true"
                class="shrink-0 border border-gray-600 hover:border-purple-500 bg-gray-800 hover:bg-purple-500/10 text-gray-400 hover:text-purple-300 rounded-xl px-3 py-2 text-sm font-medium transition-all">
                + Nueva
              </button>
            </div>
          </div>

          <!-- Marca / Modelo -->
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="field-label">Marca</label>
              <input v-model="form.marca" placeholder="Apple" class="field" />
            </div>
            <div>
              <label class="field-label">Modelo</label>
              <input v-model="form.modelo" placeholder="MKGQ3LL/A" class="field" />
            </div>
          </div>

          <!-- Precio -->
          <div>
            <label class="field-label">Precio (COP)</label>
            <input v-model="form.precio" type="number" placeholder="5900000" class="field" />
          </div>

          <!-- Descripción -->
          <div>
            <label class="field-label">Especificaciones técnicas</label>
            <textarea v-model="form.descripcion_tecnica"
              placeholder="Chip M3, 16GB RAM, 512GB SSD, pantalla 14&quot; Liquid Retina..."
              rows="3" class="field resize-none" />
          </div>

          <!-- Estado (solo edición) -->
          <div v-if="modoEdicion">
            <label class="field-label">Estado</label>
            <select v-model="form.estado" class="field">
              <option value="disponible">✅ Disponible</option>
              <option value="reservado">🕐 Reservado</option>
              <option value="vendido">✔ Vendido</option>
              <option value="pausado">⏸ Pausado</option>
            </select>
          </div>

          <!-- Precio negociable -->
          <label class="flex items-center gap-3 cursor-pointer select-none p-4 rounded-xl border border-gray-700 hover:border-gray-600 transition-colors">
            <input type="checkbox" v-model="form.precio_negociable" class="w-5 h-5 accent-purple-500 rounded" />
            <div>
              <div class="text-white font-medium">Precio negociable</div>
              <div class="text-gray-400 text-sm">El bot responderá a ofertas</div>
            </div>
          </label>

          <div v-if="form.precio_negociable">
            <label class="field-label">Precio mínimo <span class="text-purple-400">(el bot no aceptará menos)</span></label>
            <input v-model="form.precio_minimo" type="number" placeholder="Ej: 4500000" class="field" />
          </div>

          <!-- Fotos -->
          <div>
            <label class="field-label">{{ modoEdicion ? 'Foto principal' : 'Fotos (hasta 10, 1ra principal)' }}</label>
            <div v-if="modoEdicion">
              <!-- Single photo for edit -->
              <label class="foto-label">
                <span class="text-2xl">{{ fotoPreview ? '🖼️' : '📷' }}</span>
                <span class="text-sm" :class="fotoPreview ? 'text-white' : 'text-gray-400'">
                  {{ fotoArchivo ? fotoArchivo.name : (fotoEsExistente ? 'Foto actual · clic para reemplazar' : 'Clic para seleccionar imagen') }}
                </span>
                <input type="file" accept="image/*" class="hidden" @change="seleccionarFoto" />
              </label>
              <div v-if="fotoPreview" class="relative mt-2 h-44 rounded-xl overflow-hidden border border-gray-700">
                <img :src="fotoPreview" class="w-full h-full object-cover" />
                <button @click="limpiarFoto" type="button"
                  class="absolute top-2 right-2 bg-black/70 hover:bg-black/90 text-white rounded-full w-7 h-7 flex items-center justify-center text-sm transition-colors">
                  ✕
                </button>
              </div>
            </div>
            <div v-else>
              <!-- Multi photos for create -->
              <label class="foto-label">
                <span class="text-2xl">📸</span>
                <span class="text-sm text-gray-400">
                  {{ fotosArchivos.length === 0 ? 'Clic o arrastra para seleccionar múltiples imágenes' : `${fotosArchivos.length} foto(s)` }}
                </span>
                <input type="file" multiple accept="image/*" class="hidden" @change="seleccionarFotos" />
              </label>
              <div v-if="fotosPreviewUrls.length > 0" class="foto-grid mt-3">
                <div v-for="(url, i) in fotosPreviewUrls" :key="i" class="foto-preview">
                  <img :src="url" class="foto-preview-img" alt="Vista previa" />
                  <button @click="removerFoto(i)" type="button" class="foto-remove">✕</button>
                </div>
              </div>
              <p class="text-xs text-gray-400 mt-2">JPG, PNG, WebP | Máx 10MB cada | Primera foto será la principal</p>
            </div>
          </div>
        </div>

        <!-- Error & Buttons -->
        <div v-if="errorGuardar"
          class="mt-4 flex items-start gap-2 bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-3 text-red-400 text-sm">
          <span>⚠️</span> {{ errorGuardar }}
        </div>

        <div class="flex gap-3 mt-6">
          <button @click="cerrarModal" class="btn-secondary flex-1">Cancelar</button>
          <button @click="guardar" :disabled="guardando" class="btn-primary flex-1">
            {{ guardando ? '⏳ Guardando...' : (modoEdicion ? 'Actualizar' : 'Crear producto') }}
          </button>
        </div>
      </div>
    </div>

    <!-- ══ Mini modal nueva categoría ══════════════════════════ -->
    <div v-if="mostrarCatModal" class="modal-overlay z-60" @click.self="mostrarCatModal = false">
      <div class="modal-card max-w-sm">
        <div class="flex items-center justify-between mb-5">
          <h3 class="text-white font-bold text-lg">Nueva categoría</h3>
          <button @click="mostrarCatModal = false" class="text-gray-500 hover:text-white transition-colors">✕</button>
        </div>

        <div class="flex flex-col gap-4">
          <div>
            <label class="field-label">Nombre</label>
            <input v-model="nuevaCat.nombre" placeholder="Ej: Computadores" class="field" />
          </div>

          <div>
            <label class="field-label">
              Emoji seleccionado:
              <span class="text-2xl ml-1">{{ nuevaCat.emoji }}</span>
            </label>
            <div class="emoji-grid">
              <button v-for="em in EMOJIS_TECH" :key="em"
                type="button"
                @click="nuevaCat.emoji = em"
                :class="nuevaCat.emoji === em ? 'emoji-btn emoji-selected' : 'emoji-btn'">
                {{ em }}
              </button>
            </div>
          </div>
        </div>

        <div class="flex gap-3 mt-5">
          <button @click="mostrarCatModal = false" class="btn-secondary flex-1">Cancelar</button>
          <button @click="crearCategoria" :disabled="guardandoCat" class="btn-primary flex-1">
            {{ guardandoCat ? 'Guardando...' : 'Crear categoría' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ══ Modal generar contenido ══════════════════════════════ -->
    <div v-if="mostrarGenerador" class="modal-overlay" @click.self="mostrarGenerador = false">
      <div class="modal-card max-w-md">
        <div class="flex items-center justify-between mb-5">
          <div>
            <h2 class="text-white font-bold text-lg">✨ Generar contenido</h2>
            <p class="text-sm text-gray-400 mt-1">
              {{ productoGenerador?.nombre || 'Producto seleccionado' }}
            </p>
            <p class="text-xs text-gray-500 mt-2">
              El agente creativo elegirá la foto principal, decidirá si conviene carrusel y preparará borradores visuales para revisar.
            </p>
          </div>
          <button @click="mostrarGenerador = false" class="text-gray-500 hover:text-white transition-colors">✕</button>
        </div>

        <div class="flex flex-col gap-3">
          <label class="field-label">¿Qué quieres generar en borrador?</label>

          <button type="button"
            @click="toggleFormatoGenerador('post')"
            :class="['content-type-btn', { selected: formatosGenerador.includes('post') }]">
            <span class="text-xl">📝</span>
            <span class="flex-1 text-left">
              <strong class="block text-white">Post</strong>
              <span class="text-xs text-gray-400">Texto comercial y pieza base para revisar.</span>
            </span>
          </button>

          <button type="button"
            @click="toggleFormatoGenerador('reel')"
            :class="['content-type-btn', { selected: formatosGenerador.includes('reel') }]">
            <span class="text-xl">🎬</span>
            <span class="flex-1 text-left">
              <strong class="block text-white">Reel</strong>
              <span class="text-xs text-gray-400">Hook, guion corto y caption en borrador.</span>
            </span>
          </button>

          <button type="button"
            @click="toggleFormatoGenerador('story')"
            :class="['content-type-btn', { selected: formatosGenerador.includes('story') }]">
            <span class="text-xl">📱</span>
            <span class="flex-1 text-left">
              <strong class="block text-white">Story</strong>
              <span class="text-xs text-gray-400">Mensaje corto y visual pensado para formato vertical.</span>
            </span>
          </button>

          <p v-if="errorGenerador" class="text-sm text-red-400">
            {{ errorGenerador }}
          </p>
        </div>

        <div class="flex gap-3 mt-5">
          <button @click="mostrarGenerador = false" class="btn-secondary flex-1">Cancelar</button>
          <button @click="generar" :disabled="pubStore.generando" class="btn-primary flex-1">
            {{ pubStore.generando ? '⏳ Generando...' : '✨ Crear borradores' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ══ Modal Automatizar Contenido ═══════════════════════════════ -->
    <AutomatizarContenidoModal
      v-model="mostrarAutomatizar"
      :producto="productoAutomatizar"
    />
  </div>
</template>

<style scoped>
/* ── Botones ─────────────────────────────────────────── */
.btn-primary {
  background: linear-gradient(135deg, #9333ea, #7c3aed);
  color: white;
  padding: 0.6rem 1.25rem;
  border-radius: 0.75rem;
  font-size: 0.875rem;
  font-weight: 600;
  border: none;
  cursor: pointer;
  transition: opacity 0.15s, transform 0.1s;
  white-space: nowrap;
}
.btn-primary:hover { opacity: 0.9; transform: translateY(-1px); }
.btn-primary:active { transform: translateY(0); }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }

.generate-btn {
  border: 1px solid rgba(168, 85, 247, 0.35);
  background: rgba(168, 85, 247, 0.08);
  color: #d8b4fe;
  border-radius: 9999px;
  padding: 0.45rem 0.8rem;
  font-size: 0.75rem;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.15s, transform 0.15s, background-color 0.15s, color 0.15s;
}
.generate-btn:hover {
  background: rgba(168, 85, 247, 0.18);
  color: white;
  transform: translateY(-1px);
}

.btn-secondary {
  background-color: #1f2937;
  color: #d1d5db;
  padding: 0.6rem 1.25rem;
  border-radius: 0.75rem;
  font-size: 0.875rem;
  font-weight: 600;
  border: 1px solid #374151;
  cursor: pointer;
  transition: background-color 0.15s, color 0.15s;
}
.btn-secondary:hover { background-color: #374151; color: white; }

/* ── Filtros ─────────────────────────────────────────── */
.search-wrap {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background-color: #1f2937;
  border: 1px solid #374151;
  border-radius: 9999px;
  padding: 0.4rem 0.875rem;
  flex: 1;
  min-width: 180px;
  transition: border-color 0.2s;
}
.search-wrap:focus-within { border-color: #a855f7; }
.search-icon { font-size: 0.875rem; }
.search-input {
  background: transparent;
  border: none;
  outline: none;
  color: white;
  font-size: 0.875rem;
  width: 100%;
}
.search-input::placeholder { color: #6b7280; }

.chip-select {
  background-color: #1f2937;
  border: 1px solid #374151;
  border-radius: 9999px;
  color: #d1d5db;
  padding: 0.4rem 0.875rem;
  font-size: 0.8125rem;
  font-weight: 500;
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s;
}
.chip-select:hover { border-color: #6b7280; color: white; }
.chip-select:focus { border-color: #a855f7; }
.chip-select option { background-color: #111827; }

/* ── Lista de productos ──────────────────────────────── */
.producto-list {
  background-color: #111827;
  border: 1px solid #1f2937;
  border-radius: 1rem;
  overflow: hidden;
}

.producto-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.875rem 1rem;
  border-bottom: 1px solid #1f2937;
  border-left: 3px solid transparent;
  transition: background-color 0.15s, border-left-color 0.15s, box-shadow 0.15s;
  cursor: default;
}
.producto-row:last-child { border-bottom: none; }
.producto-row:hover {
  background-color: rgba(168, 85, 247, 0.04);
  border-left-color: #a855f7;
  box-shadow: inset 0 0 0 1px rgba(168, 85, 247, 0.08);
}

.thumbnail {
  width: 48px;
  height: 48px;
  border-radius: 0.625rem;
  overflow: hidden;
  flex-shrink: 0;
  background: rgba(168, 85, 247, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.375rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}

.action-btn {
  width: 2rem;
  height: 2rem;
  border-radius: 0.5rem;
  border: none;
  cursor: pointer;
  font-size: 0.875rem;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity 0.15s, background-color 0.15s, color 0.15s;
  background: transparent;
}

/* ── Badges de estado ────────────────────────────────── */
.badge, .badge-api-ok, .badge-api-empty, .badge-api-error {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  padding: 0.25rem 0.625rem;
  border-radius: 9999px;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}
.badge-api-ok { background: rgba(34,197,94,0.15); color: #4ade80; border: 1px solid rgba(34,197,94,0.25); }
.badge-api-empty { background: rgba(99,102,241,0.15); color: #818cf8; border: 1px solid rgba(99,102,241,0.25); }
.badge-api-error { background: rgba(239,68,68,0.15); color: #f87171; border: 1px solid rgba(239,68,68,0.25); }
.badge-disponible { background: rgba(34,197,94,0.15); color: #4ade80; border: 1px solid rgba(34,197,94,0.25); }
.badge-reservado  { background: rgba(234,179,8,0.15);  color: #facc15; border: 1px solid rgba(234,179,8,0.25); }
.badge-vendido    { background: rgba(107,114,128,0.15); color: #9ca3af; border: 1px solid rgba(107,114,128,0.25); }
.badge-pausado    { background: rgba(239,68,68,0.15);   color: #f87171; border: 1px solid rgba(239,68,68,0.25); }

.pulse-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: #4ade80;
  animation: pulse-green 1.8s ease-in-out infinite;
  flex-shrink: 0;
}
@keyframes pulse-green {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.7); }
}

/* ── Modales ─────────────────────────────────────────── */
.modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.75);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}
.z-60 { z-index: 60; }

.modal-card {
  background: #0f172a;
  border: 1px solid #1e293b;
  border-radius: 1.25rem;
  padding: 1.75rem;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  box-shadow: 0 25px 60px rgba(0,0,0,0.6), 0 0 0 1px rgba(168,85,247,0.08);
}

/* ── Fields ──────────────────────────────────────────── */
.field-label {
  display: block;
  color: #9ca3af;
  font-size: 0.75rem;
  font-weight: 500;
  margin-bottom: 0.375rem;
}

.field {
  width: 100%;
  background-color: #1e293b;
  color: white;
  border: 1px solid #334155;
  border-radius: 0.75rem;
  padding: 0.625rem 0.875rem;
  font-size: 0.875rem;
  outline: none;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.field:focus {
  border-color: #a855f7;
  box-shadow: 0 0 0 3px rgba(168, 85, 247, 0.15);
}
.field::placeholder { color: #475569; }
.field option { background-color: #0f172a; }

.foto-label {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  background-color: #1e293b;
  border: 1px dashed #334155;
  border-radius: 0.75rem;
  padding: 0.875rem 1rem;
  cursor: pointer;
  transition: border-color 0.2s, background-color 0.2s;
}
.foto-label:hover { border-color: #a855f7; background-color: rgba(168,85,247,0.05); }

/* ── Grilla de emojis ────────────────────────────────── */
.emoji-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 0.375rem;
  margin-top: 0.5rem;
  overflow-x: hidden;
}
.emoji-btn {
  font-size: 1.375rem;
  padding: 0.375rem;
  border-radius: 0.5rem;
  border: 2px solid transparent;
  background: #1e293b;
  cursor: pointer;
  transition: border-color 0.15s, background-color 0.15s, transform 0.1s;
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}
.emoji-btn:hover { background-color: #334155; transform: scale(1.15); }
.emoji-selected {
  border-color: #a855f7;
  background-color: rgba(168, 85, 247, 0.2);
  box-shadow: 0 0 0 1px rgba(168,85,247,0.4);
}

.content-type-btn {
  display: flex;
  align-items: center;
  gap: 0.875rem;
  width: 100%;
  background: #111827;
  border: 1px solid #334155;
  border-radius: 0.9rem;
  padding: 0.95rem 1rem;
  cursor: pointer;
  transition: border-color 0.2s ease, background-color 0.2s ease, transform 0.15s ease;
}
.content-type-btn:hover {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.08);
  transform: translateY(-1px);
}
.content-type-btn.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.14);
  box-shadow: 0 0 0 1px rgba(168, 85, 247, 0.2);
}



.foto-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 0.75rem;
}

.foto-preview {
  position: relative;
  height: 120px;
  border-radius: 0.75rem;
  overflow: hidden;
  border: 2px solid #374151;
  background: #1e293b;
}

.foto-preview-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.foto-remove {
  position: absolute;
  top: 4px;
  right: 4px;
  background: rgba(0,0,0,0.7);
  color: white;
  border: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  font-size: 12px;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.2s;
}

.foto-preview:hover .foto-remove {
  opacity: 1;
}
</style>
