<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProductosStore } from '../../stores/productos'
import { useMarketplaceStore } from '../../stores/marketplace'
import MarketplaceGrid from '../../components/MarketplaceGrid.vue'

const router = useRouter()

const productosStore = useProductosStore()
const marketStore   = useMarketplaceStore()

// ── Constantes ────────────────────────────────────────────
const CATEGORIAS = [
  'Electrónica e informática', 'Teléfonos móviles', 'Electrodomésticos',
  'Videojuegos', 'Muebles', 'Hogar', 'Ropa y calzado de mujer',
  'Ropa y calzado de hombre', 'Joyas y accesorios', 'Salud y belleza',
  'Bebés y niños', 'Juguetes y juegos', 'Deportes y actividades al aire libre',
  'Bicicletas', 'Arte y manualidades', 'Instrumentos musicales',
  'Recambios de automóviles', 'Vehículos', 'Suministros para mascotas',
  'Bolsos y equipaje', 'Literatura, cine y música', 'Herramientas',
  'Jardinería', 'Antigüedades y artículos coleccionables',
  'Venta de artículos de segunda mano', 'Varios',
]
const ESTADOS_PRODUCTO = ['Nuevo', 'Usado - Como nuevo', 'Usado - Buen estado', 'Usado - Aceptable']
const ENTREGA_OPCIONES = ['Encuentro en un lugar público', 'Recogida en la puerta', 'Entrega en la puerta']

// ── Estado del stepper ─────────────────────────────────────
const paso = ref(0) // 0=lista, 1=selector, 2=form, 3=preview

// Paso 1
const busqueda      = ref('')
const productoSel   = ref(null)

// Paso 2
const tagInput = ref('')
const form = ref({
  titulo: '', precio: '', marca: '', descripcion: '',
  categoria: 'Electrónica e informática',
  estado: 'Usado - Como nuevo',
  disponibilidad: 'artículo único',
  entrega: ['Recogida en la puerta', 'Entrega en la puerta'],
  etiquetas: [], fotos_urls: [], sku: '',
  campos_extra: {},  // { "Modelo": "iPhone XR", ... }
})
const camposCategoria = ref([])
const aprendidos = ref(false)

// ── Vista paso 0 ──────────────────────────────────────────
// Adapta el shape del store al formato que espera MarketplaceGrid:
//   productoNombre → nombre, fotoUrl → imagen_url
//   publicando → en_proceso, error → con_error
const historialMapeado = computed(() =>
  marketStore.historial.map(h => ({
    id:                h.id,
    nombre:            h.productoNombre,
    categoria:         '',
    marca:             '',
    precio:            h.productoPrecio,
    estado:            h.estado === 'publicando' ? 'en_proceso'
                     : h.estado === 'error'      ? 'con_error'
                     :                             'publicado',
    imagen_url:        h.fotoUrl || '',
    precio_negociable: false,
  }))
)

async function handleDelete(id) {
  try {
    await marketStore.eliminar(id)
  } catch {
    // revert: re-fetch if delete failed
    await marketStore.fetchHistorial()
  }
}

// Paso 3 / publicación
const publicando  = ref(false)
const jobId       = ref(null)
const jobEstado   = ref(null)  // iniciando | ejecutando | completado | error
const jobMensaje  = ref('')
let   pollInterval = null

// ── Computed ───────────────────────────────────────────────
const productosFiltrados = computed(() => {
  const q = busqueda.value.toLowerCase()
  return productosStore.productos.filter(p =>
    p.nombre.toLowerCase().includes(q) ||
    (p.marca || '').toLowerCase().includes(q)
  )
})

const fotoPrincipal = computed(() => {
  if (!productoSel.value) return null
  return productoSel.value.fotos?.[0]?.url_cloudinary || null
})

const pasoLabel = computed(() => ['', 'Elegir producto', 'Configurar', 'Vista previa'][paso.value])

// ── Montaje ────────────────────────────────────────────────
onMounted(async () => {
  await Promise.all([
    marketStore.fetchCuenta(),
    marketStore.fetchHistorial(),
  ])
})

// ── Watch categoria → cargar campos dinámicos ─────────────
watch(() => form.value.categoria, async (cat) => {
  const r = await marketStore.fetchCamposCategoria(cat)
  camposCategoria.value = r.campos
  aprendidos.value = r.aprendidos
  // Reset dynamic values
  form.value.campos_extra = {}
}, { immediate: false })

// ── Acciones ───────────────────────────────────────────────
function iniciarFlujo() {
  productosStore.cargarProductos()
  paso.value = 1
}

async function seleccionarProducto(p) {
  productoSel.value = p
  form.value.titulo       = p.nombre
  form.value.precio       = String(p.precio)
  form.value.marca        = p.marca || ''
  form.value.descripcion  = p.descripcion_tecnica || ''
  form.value.fotos_urls   = (p.fotos || []).map(f => f.url_cloudinary)
  form.value.campos_extra = {}

  // Cargar campos de la categoría actual (el store tiene cache por nombre)
  const r = await marketStore.fetchCamposCategoria(form.value.categoria)
  camposCategoria.value = r.campos
  aprendidos.value = r.aprendidos

  paso.value = 2
}

function agregarTag() {
  const t = tagInput.value.trim()
  if (t && form.value.etiquetas.length < 20 && !form.value.etiquetas.includes(t)) {
    form.value.etiquetas.push(t)
  }
  tagInput.value = ''
}

function quitarTag(i)    { form.value.etiquetas.splice(i, 1) }
function toggleEntrega(o) {
  const i = form.value.entrega.indexOf(o)
  i === -1 ? form.value.entrega.push(o) : form.value.entrega.splice(i, 1)
}

async function mejorarConIA() {
  try {
    const r = await marketStore.mejorarConIA({
      producto_id: productoSel.value.id,
      titulo:      form.value.titulo,
      descripcion: form.value.descripcion,
      precio:      Number(form.value.precio),
      marca:       form.value.marca,
    })
    if (r.titulo)      form.value.titulo      = r.titulo
    if (r.descripcion) form.value.descripcion = r.descripcion
    if (r.etiquetas)   form.value.etiquetas   = r.etiquetas.slice(0, 20)
    if (r.categoria)   form.value.categoria   = r.categoria
  } catch (e) {
    console.error('IA error:', e)
  }
}

async function publicar() {
  if (pollInterval) { clearInterval(pollInterval); pollInterval = null }
  publicando.value = true
  jobEstado.value  = 'iniciando'
  jobMensaje.value = 'Iniciando bot...'

  try {
    const jid = await marketStore.publicar(
      {
        titulo:        form.value.titulo,
        precio:        Number(form.value.precio),
        marca:         form.value.marca,
        descripcion:   form.value.descripcion,
        categoria:     form.value.categoria,
        estado:        form.value.estado,
        disponibilidad: form.value.disponibilidad,
        entrega:       form.value.entrega,
        etiquetas:     form.value.etiquetas,
        fotos_urls:    form.value.fotos_urls,
        sku:           form.value.sku,
        producto_id:   productoSel.value?.id,
        campos_extra:  form.value.campos_extra,
      },
      { nombre: productoSel.value?.nombre, precio: Number(form.value.precio), fotoUrl: fotoPrincipal.value }
    )
    jobId.value = jid
    pollInterval = setInterval(async () => {
      const s = await marketStore.pollEstado(jid)
      jobEstado.value  = s.estado
      jobMensaje.value = s.mensaje
      if (s.estado === 'completado' || s.estado === 'error') {
        clearInterval(pollInterval)
        pollInterval  = null
        publicando.value = false
      }
    }, 2000)
  } catch (e) {
    jobEstado.value  = 'error'
    jobMensaje.value = e.response?.data?.detail || 'Error al publicar'
    publicando.value = false
  }
}

function cambiarAElectronica() {
  form.value.categoria = 'Electrónica e informática'
  camposCategoria.value = []
  aprendidos.value = false
  form.value.campos_extra = {}
}

function volver()       { paso.value = Math.max(0, paso.value - 1) }
function volverALista() {
  if (pollInterval) { clearInterval(pollInterval); pollInterval = null }
  paso.value = 0; productoSel.value = null
  jobId.value = null; jobEstado.value = null; jobMensaje.value = ''
  publicando.value = false
}

function formatFecha(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('es-CO', { day: '2-digit', month: 'short', year: 'numeric' })
}


onUnmounted(() => { if (pollInterval) clearInterval(pollInterval) })
</script>

<template>
<!-- ══════════════════════════════════════════════════════════
     PASO 0 — LISTA PRINCIPAL
══════════════════════════════════════════════════════════ -->
<div v-if="paso === 0" class="space-y-5">

  <!-- ── Header ──────────────────────────────────────────── -->
  <div class="flex items-center justify-between">
    <div>
      <h1 class="text-2xl font-bold text-white flex items-center gap-2">
        <span class="text-2xl">🛒</span> Facebook Marketplace
      </h1>
      <p class="text-gray-400 text-sm mt-0.5">Publica tus productos directamente en Marketplace con IA</p>
    </div>
    <button @click="iniciarFlujo"
      :disabled="!marketStore.cuenta?.conectado"
      :title="!marketStore.cuenta?.conectado ? 'Conecta tu cuenta de Facebook primero' : ''"
      class="flex items-center gap-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 disabled:cursor-not-allowed text-white font-semibold px-5 py-2.5 rounded-xl transition-all shadow-lg shadow-purple-900/40">
      <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5">
        <path stroke-linecap="round" stroke-linejoin="round" d="M12 4v16m8-8H4"/>
      </svg>
      Nueva publicación
    </button>
  </div>

  <!-- ── Cuenta de Facebook ───────────────────────────────── -->
  <div class="bg-gray-800 border rounded-2xl p-4"
    :class="marketStore.cuenta?.conectado ? 'border-green-500/30' : 'border-yellow-500/30'">
    <div class="flex items-center gap-4">
      <div class="w-10 h-10 rounded-full flex items-center justify-center shrink-0 text-xl"
        :class="marketStore.cuenta?.conectado ? 'bg-blue-600/20' : 'bg-yellow-500/10'">
        {{ marketStore.cuenta?.conectado ? '🔵' : '⚠️' }}
      </div>
      <div class="flex-1 min-w-0">
        <p class="text-white font-semibold text-sm">Cuenta de Facebook</p>
        <p v-if="marketStore.cuenta?.conectado" class="text-green-400 text-xs mt-0.5">
          ✅ Conectado{{ marketStore.cuenta.perfil_nombre ? ` · ${marketStore.cuenta.perfil_nombre}` : '' }}
        </p>
        <p v-else class="text-yellow-400 text-xs mt-0.5">
          No conectado — configura tus cookies para publicar en Marketplace
        </p>
      </div>
      <button @click="router.push('/configuracion/marketplace')"
        class="text-xs font-semibold px-3 py-1.5 rounded-lg border transition-colors shrink-0"
        :class="marketStore.cuenta?.conectado
          ? 'text-gray-400 border-gray-600 hover:border-gray-500 hover:text-white'
          : 'text-blue-400 border-blue-500/40 hover:border-blue-400 hover:text-blue-300'">
        {{ marketStore.cuenta?.conectado ? '⚙️ Configurar' : 'Conectar cuenta →' }}
      </button>
    </div>
    <!-- Banner si no está conectado -->
    <div v-if="!marketStore.cuenta?.conectado" class="mt-3 bg-yellow-500/10 border border-yellow-500/20 rounded-xl px-4 py-3 flex items-center justify-between gap-3">
      <p class="text-yellow-300 text-xs">
        Necesitas conectar tu cuenta de Facebook para publicar en Marketplace.
      </p>
      <button @click="router.push('/configuracion/marketplace')"
        class="text-xs font-semibold text-yellow-300 hover:text-white border border-yellow-500/40 hover:border-yellow-400 px-3 py-1.5 rounded-lg transition-colors shrink-0">
        Ir a configuración →
      </button>
    </div>
  </div>

  <!-- ── Stats ────────────────────────────────────────────── -->
  <div class="grid grid-cols-3 gap-3">
    <div v-for="(s, i) in [
      { label: 'Publicados', val: marketStore.historial.filter(h=>h.estado==='publicado').length,  icono: '✅', color: 'text-green-400',  bg: 'bg-gradient-to-br from-green-950/60 to-green-900/20 border-green-500/20' },
      { label: 'En proceso', val: marketStore.historial.filter(h=>h.estado==='publicando').length, icono: '⏳', color: 'text-yellow-400', bg: 'bg-gradient-to-br from-yellow-950/60 to-yellow-900/20 border-yellow-500/20' },
      { label: 'Con error',  val: marketStore.historial.filter(h=>h.estado==='error').length,      icono: '❌', color: 'text-red-400',    bg: 'bg-gradient-to-br from-red-950/60 to-red-900/20 border-red-500/20' },
    ]" :key="i"
      :class="['rounded-2xl border p-4 text-left', s.bg]">
      <div class="text-2xl mb-1">{{ s.icono }}</div>
      <div :class="['text-3xl font-black tabular-nums', s.color]">{{ s.val }}</div>
      <div class="text-gray-400 text-xs font-medium mt-0.5">{{ s.label }}</div>
    </div>
  </div>


  <!-- ── MarketplaceGrid ─────────────────────────────────── -->
  <MarketplaceGrid
    :products="historialMapeado"
    @delete="handleDelete"
  />


</div>

<!-- ══════════════════════════════════════════════════════════
     PASOS 1–3: STEPPER
══════════════════════════════════════════════════════════ -->
<div v-else class="max-w-3xl mx-auto space-y-6">

  <!-- Cabecera del stepper -->
  <div class="flex items-center gap-4">
    <button @click="paso === 1 ? volverALista() : volver()"
      class="p-2 rounded-lg text-gray-400 hover:text-white hover:bg-gray-700 transition-colors">
      <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
        <path stroke-linecap="round" stroke-linejoin="round" d="M15 19l-7-7 7-7"/>
      </svg>
    </button>
    <div>
      <h1 class="text-xl font-bold text-white">{{ pasoLabel }}</h1>
      <p class="text-gray-500 text-xs">Paso {{ paso }} de 3</p>
    </div>
    <div class="ml-auto flex items-center gap-2">
      <div v-for="n in 3" :key="n" :class="[
        'w-8 h-1.5 rounded-full transition-all',
        n < paso ? 'bg-purple-500' : n === paso ? 'bg-purple-400' : 'bg-gray-700'
      ]"></div>
    </div>
  </div>

  <!-- ─── PASO 1: SELECTOR DE PRODUCTO ─────────────────────── -->
  <div v-if="paso === 1" class="space-y-4">
    <input v-model="busqueda" type="text" placeholder="Buscar producto por nombre o marca..."
      class="w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-3 focus:outline-none focus:border-purple-500 transition-colors placeholder-gray-500" />

    <div v-if="productosStore.cargando" class="flex items-center justify-center py-20">
      <div class="w-8 h-8 border-2 border-purple-500 border-t-transparent rounded-full animate-spin"></div>
    </div>

    <div v-else-if="productosFiltrados.length === 0"
      class="bg-gray-800 border border-gray-700 rounded-xl p-12 text-center text-gray-500">
      No hay productos disponibles
    </div>

    <div v-else class="grid grid-cols-2 gap-3 sm:grid-cols-3">
      <button v-for="p in productosFiltrados" :key="p.id"
        @click="seleccionarProducto(p)"
        class="bg-gray-800 border border-gray-700 hover:border-purple-500 rounded-xl overflow-hidden text-left transition-all group">
        <div class="aspect-square bg-gray-700 overflow-hidden">
          <img v-if="p.fotos?.[0]?.url_cloudinary"
            :src="p.fotos[0].url_cloudinary"
            class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
          <div v-else class="w-full h-full flex items-center justify-center text-4xl">📦</div>
        </div>
        <div class="p-3">
          <p class="text-white text-sm font-semibold truncate">{{ p.nombre }}</p>
          <p class="text-gray-400 text-xs">{{ p.marca || '—' }}</p>
          <p class="text-purple-400 text-sm font-bold mt-1">${{ Number(p.precio).toLocaleString('es-CO') }}</p>
        </div>
      </button>
    </div>
  </div>

  <!-- ─── PASO 2: FORMULARIO ────────────────────────────────── -->
  <div v-else-if="paso === 2" class="space-y-5">

    <!-- Producto seleccionado (resumen) -->
    <div class="flex items-center gap-3 bg-gray-800 border border-purple-500/30 rounded-xl p-3">
      <div class="w-12 h-12 rounded-lg bg-gray-700 overflow-hidden shrink-0">
        <img v-if="fotoPrincipal" :src="fotoPrincipal" class="w-full h-full object-cover" />
        <div v-else class="w-full h-full flex items-center justify-center text-xl">📦</div>
      </div>
      <div class="flex-1 min-w-0">
        <p class="text-white font-semibold text-sm truncate">{{ productoSel?.nombre }}</p>
        <p class="text-gray-400 text-xs">{{ productoSel?.marca || '' }} · ${{ Number(productoSel?.precio).toLocaleString('es-CO') }}</p>
      </div>
      <button @click="paso = 1" class="text-gray-500 hover:text-purple-400 text-xs transition-colors">Cambiar</button>
    </div>

    <!-- Botón IA -->
    <button @click="mejorarConIA" :disabled="marketStore.mejorando"
      class="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-purple-700 to-purple-600 hover:from-purple-600 hover:to-purple-500 disabled:opacity-60 text-white font-semibold py-2.5 rounded-xl transition-all">
      <span v-if="marketStore.mejorando" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
      <span v-else>✨</span>
      {{ marketStore.mejorando ? 'Mejorando con IA...' : 'Mejorar todo con IA' }}
    </button>

    <!-- Campos automáticos -->
    <div class="grid gap-4">
      <label class="block">
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Título</span>
        <input v-model="form.titulo" type="text" maxlength="80"
          class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors" />
        <span class="text-gray-600 text-xs float-right mt-1">{{ form.titulo.length }}/80</span>
      </label>

      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Precio (USD)</span>
          <input v-model="form.precio" type="number" min="0"
            class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors" />
        </label>
        <label class="block">
          <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Marca</span>
          <input v-model="form.marca" type="text"
            class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors" />
        </label>
      </div>
    </div>

    <!-- Campos manuales -->
    <div class="grid gap-4">
      <label class="block">
        <div class="flex items-center gap-2">
          <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Categoría</span>
          <span v-if="aprendidos"
            class="text-xs bg-purple-900/40 border border-purple-500/30 text-purple-400 px-2 py-0.5 rounded-full">
            ✨ Campos aprendidos
          </span>
        </div>
        <select v-model="form.categoria"
          class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors">
          <option v-for="c in CATEGORIAS" :key="c" :value="c">{{ c }}</option>
        </select>
      </label>

      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Estado</span>
          <select v-model="form.estado"
            class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors">
            <option v-for="e in ESTADOS_PRODUCTO" :key="e" :value="e">{{ e }}</option>
          </select>
        </label>
        <label class="block">
          <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Disponibilidad</span>
          <select v-model="form.disponibilidad"
            class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors">
            <option value="artículo único">Artículo único</option>
            <option value="disponible">Disponible</option>
          </select>
        </label>
      </div>

      <!-- Descripción -->
      <label class="block">
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Descripción</span>
        <textarea v-model="form.descripcion" rows="4" maxlength="500"
          class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors resize-none"></textarea>
        <span class="text-gray-600 text-xs float-right mt-1">{{ form.descripcion.length }}/500</span>
      </label>

      <!-- ── Campos dinámicos aprendidos ─────────────────── -->
      <template v-if="camposCategoria.length > 0">
        <div class="border-t border-gray-700 pt-4">
          <p class="text-gray-400 text-xs font-medium uppercase tracking-wide mb-3">Campos de la categoría</p>
          <div class="grid gap-3">
            <template v-for="campo in camposCategoria" :key="campo.nombre">
              <!-- Select -->
              <label v-if="campo.tipo === 'select'" class="block">
                <span class="text-gray-400 text-xs font-medium">
                  {{ campo.nombre }}
                  <span v-if="campo.requerido" class="text-red-400">*</span>
                </span>
                <select v-model="form.campos_extra[campo.nombre]"
                  class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors text-sm">
                  <option value="">— Seleccionar —</option>
                  <option v-for="op in campo.opciones" :key="op" :value="op">{{ op }}</option>
                </select>
              </label>
              <!-- Number -->
              <label v-else-if="campo.tipo === 'number'" class="block">
                <span class="text-gray-400 text-xs font-medium">
                  {{ campo.nombre }}
                  <span v-if="campo.requerido" class="text-red-400">*</span>
                </span>
                <input v-model="form.campos_extra[campo.nombre]" type="number"
                  class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors text-sm" />
              </label>
              <!-- Text (default) -->
              <label v-else class="block">
                <span class="text-gray-400 text-xs font-medium">
                  {{ campo.nombre }}
                  <span v-if="campo.requerido" class="text-red-400">*</span>
                </span>
                <input v-model="form.campos_extra[campo.nombre]" type="text"
                  class="mt-1 w-full bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors text-sm" />
              </label>
            </template>
          </div>

          <!-- Botón fallback -->
          <button @click="cambiarAElectronica"
            class="mt-3 text-xs text-gray-500 hover:text-purple-400 transition-colors underline">
            ¿No encuentras tu modelo? → Usar "Electrónica e informática"
          </button>
        </div>
      </template>

      <!-- Etiquetas -->
      <div>
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Etiquetas <span class="text-gray-600 normal-case">({{ form.etiquetas.length }}/20)</span></span>
        <div class="mt-1 flex gap-2">
          <input v-model="tagInput" type="text" placeholder="Agregar etiqueta..."
            @keydown.enter.prevent="agregarTag"
            class="flex-1 bg-gray-800 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors placeholder-gray-500" />
          <button @click="agregarTag"
            class="px-4 py-2.5 bg-gray-700 hover:bg-gray-600 text-white rounded-xl transition-colors font-bold text-lg">+</button>
        </div>
        <div v-if="form.etiquetas.length" class="flex flex-wrap gap-2 mt-2">
          <span v-for="(t, i) in form.etiquetas" :key="i"
            class="flex items-center gap-1.5 bg-purple-900/40 border border-purple-500/30 text-purple-300 text-xs px-3 py-1 rounded-full">
            {{ t }}
            <button @click="quitarTag(i)" class="text-purple-500 hover:text-white transition-colors">×</button>
          </span>
        </div>
      </div>

      <!-- Entrega -->
      <div>
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Preferencias de entrega</span>
        <div class="mt-2 space-y-2">
          <label v-for="op in ENTREGA_OPCIONES" :key="op"
            class="flex items-center gap-3 p-3 bg-gray-800 border rounded-xl cursor-pointer transition-colors"
            :class="form.entrega.includes(op) ? 'border-purple-500/50 bg-purple-900/20' : 'border-gray-700 hover:border-gray-600'">
            <input type="checkbox" :checked="form.entrega.includes(op)" @change="toggleEntrega(op)" class="accent-purple-500 w-4 h-4" />
            <span class="text-gray-300 text-sm">{{ op }}</span>
          </label>
        </div>
      </div>
    </div>

    <!-- Fotos cargadas -->
    <div v-if="form.fotos_urls.length">
      <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Fotos ({{ form.fotos_urls.length }})</span>
      <div class="mt-2 flex gap-2 flex-wrap">
        <div v-for="(url, i) in form.fotos_urls.slice(0, 6)" :key="i"
          class="w-16 h-16 rounded-lg overflow-hidden bg-gray-700 border border-gray-600">
          <img :src="url" class="w-full h-full object-cover" />
        </div>
      </div>
    </div>

    <button @click="paso = 3"
      :disabled="!form.titulo || !form.precio"
      class="w-full bg-purple-600 hover:bg-purple-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold py-3 rounded-xl transition-all">
      Ver vista previa →
    </button>
  </div>

  <!-- ─── PASO 3: PREVIEW + PUBLICAR ────────────────────────── -->
  <div v-else-if="paso === 3" class="space-y-5">

    <!-- Preview card estilo Marketplace -->
    <div v-if="!publicando && jobEstado !== 'completado'" class="bg-gray-800 border border-gray-700 rounded-2xl overflow-hidden">
      <div class="aspect-video bg-gray-700 overflow-hidden">
        <img v-if="fotoPrincipal" :src="fotoPrincipal" class="w-full h-full object-cover" />
        <div v-else class="w-full h-full flex items-center justify-center text-5xl">📦</div>
      </div>
      <div class="p-5 space-y-3">
        <div class="flex items-start justify-between gap-2">
          <h2 class="text-white font-bold text-lg leading-tight">{{ form.titulo }}</h2>
          <span class="text-purple-400 font-bold text-xl shrink-0">${{ Number(form.precio).toLocaleString('es-CO') }}</span>
        </div>
        <div class="flex flex-wrap gap-2">
          <span class="bg-gray-700 text-gray-300 text-xs px-2.5 py-1 rounded-full">{{ form.categoria }}</span>
          <span class="bg-gray-700 text-gray-300 text-xs px-2.5 py-1 rounded-full">{{ form.estado }}</span>
          <span v-if="form.marca" class="bg-gray-700 text-gray-300 text-xs px-2.5 py-1 rounded-full">{{ form.marca }}</span>
        </div>
        <p class="text-gray-400 text-sm whitespace-pre-line line-clamp-4">{{ form.descripcion }}</p>
        <div v-if="form.etiquetas.length" class="flex flex-wrap gap-1.5">
          <span v-for="t in form.etiquetas.slice(0, 8)" :key="t"
            class="text-purple-400 text-xs">#{{ t.replace(/\s+/g, '') }}</span>
        </div>
        <div v-if="form.entrega.length" class="flex flex-wrap gap-2 pt-1">
          <span v-for="e in form.entrega" :key="e"
            class="flex items-center gap-1 text-gray-400 text-xs">
            <svg class="w-3 h-3 text-green-400" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd"/></svg>
            {{ e }}
          </span>
        </div>
      </div>
    </div>

    <!-- Estado de publicación en tiempo real -->
    <div v-if="publicando || jobEstado" class="bg-gray-800 border border-gray-700 rounded-2xl p-6 space-y-4">
      <h3 class="text-white font-semibold">Estado de publicación</h3>
      <div class="space-y-3">
        <div v-for="(step, i) in [
          { label: 'Iniciando bot de Playwright', estados: ['iniciando', 'ejecutando', 'completado'] },
          { label: 'Completando formulario en Marketplace', estados: ['ejecutando', 'completado'] },
          { label: 'Publicando en Facebook Marketplace', estados: ['completado'] },
        ]" :key="i" class="flex items-center gap-3">
          <div :class="[
            'w-6 h-6 rounded-full flex items-center justify-center shrink-0 text-xs',
            step.estados.includes(jobEstado) ? 'bg-purple-600 text-white' :
            jobEstado === 'error' && i === 0 ? 'bg-red-600 text-white' : 'bg-gray-700 text-gray-500'
          ]">
            <template v-if="step.estados.includes(jobEstado) && jobEstado !== 'completado' && i === step.estados.indexOf(jobEstado)">
              <div class="w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            </template>
            <template v-else-if="jobEstado === 'completado' || (step.estados.includes(jobEstado) && step.estados.indexOf(jobEstado) > i)">✓</template>
            <template v-else>{{ i + 1 }}</template>
          </div>
          <span :class="[
            'text-sm',
            step.estados.includes(jobEstado) ? 'text-white' : 'text-gray-500'
          ]">{{ step.label }}</span>
        </div>
      </div>

      <!-- Error -->
      <div v-if="jobEstado === 'error'" class="bg-red-900/20 border border-red-500/30 rounded-xl p-3">
        <p class="text-red-400 text-sm">{{ jobMensaje }}</p>
      </div>

      <!-- Éxito -->
      <div v-if="jobEstado === 'completado'" class="bg-green-900/20 border border-green-500/30 rounded-xl p-4 text-center">
        <div class="text-3xl mb-2">🎉</div>
        <p class="text-green-400 font-semibold">¡Publicado exitosamente!</p>
        <p class="text-gray-400 text-sm mt-1">Tu producto ya está visible en Facebook Marketplace</p>
        <button @click="volverALista" class="mt-3 text-purple-400 hover:text-purple-300 text-sm transition-colors">
          Ver historial →
        </button>
      </div>
    </div>

    <!-- Botones de acción -->
    <div v-if="!publicando && jobEstado !== 'completado'" class="flex gap-3">
      <button @click="paso = 2"
        class="flex-1 bg-gray-700 hover:bg-gray-600 text-white font-semibold py-3 rounded-xl transition-colors">
        Editar
      </button>
      <button @click="publicar"
        class="flex-[2] flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-500 text-white font-semibold py-3 rounded-xl transition-all shadow-lg shadow-blue-900/40">
        <span>🚀</span> Publicar en Marketplace
      </button>
    </div>
  </div>

</div>
</template>

<style scoped>
/* ── Entrada de cards con TransitionGroup ─────────────────── */
.card-enter-active {
  transition: all 0.28s cubic-bezier(0.34, 1.4, 0.64, 1);
}
.card-leave-active {
  transition: all 0.18s ease;
}
.card-enter-from {
  opacity: 0;
  transform: translateY(14px) scale(0.97);
}
.card-leave-to {
  opacity: 0;
  transform: scale(0.95);
}
.card-move {
  transition: transform 0.22s ease;
}

/* Hover sutil en fila de lista */
.bg-gray-750 { background-color: #2a3444; }
</style>
