# TechSell Vue 3 Patterns

Vue 3 · Composition API (`<script setup>`) · Pinia · Vue Router · Axios

---

## Estructura de un componente

```vue
<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useProductosStore } from '../../stores/productos'
import api from '../../api/index'

// Props y emits al inicio
const props = defineProps({
  publicacion: { type: Object, required: true },
  tab:         { type: String, default: 'borradores' },
})
const emit = defineEmits(['cerrar', 'guardado'])

// Stores
const store = useProductosStore()
const router = useRouter()

// Estado local
const cargando  = ref(false)
const guardando = ref(false)
const error     = ref('')
const form      = reactive({ texto: '', precio: null })

// Computed
const esValido = computed(() => form.texto.trim().length > 0)

// Lifecycle
onMounted(() => { store.cargarProductos() })
onUnmounted(() => { /* cleanup */ })

// Handlers
async function guardar() {
  guardando.value = true
  try {
    const updated = await store.actualizarProducto(props.publicacion.id, form)
    emit('guardado', updated)
    emit('cerrar')
  } catch (e) {
    error.value = e.response?.data?.detail ?? 'Error inesperado'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <!-- template aquí -->
</template>
```

---

## Props y emits

```javascript
// defineProps con tipos y defaults
const props = defineProps({
  producto:  { type: Object,  required: true },
  modo:      { type: String,  default: 'lista' },  // 'lista' | 'grid'
  activo:    { type: Boolean, default: false },
  items:     { type: Array,   default: () => [] },
})

// defineEmits siempre listados
const emit = defineEmits(['cerrar', 'guardado', 'delete', 'view'])

// Uso en handlers
emit('guardado', updatedData)
emit('delete', props.producto.id)
```

---

## Múltiples estados de carga

Cada operación tiene su propio `ref` boolean, nunca uno compartido:

```javascript
const cargando         = ref(false)  // carga inicial de datos
const guardando        = ref(false)  // POST/PUT
const regenerando      = ref(false)  // llamada a IA
const subiendo         = ref(false)  // file upload
const eliminando       = ref(false)  // DELETE

// Template: deshabilitar mientras cualquiera esté activo
:disabled="guardando || subiendo"
{{ guardando ? 'Guardando...' : subiendo ? 'Subiendo...' : '💾 Guardar' }}
```

---

## File upload (Cloudinary vía backend)

```javascript
async function handleFileUpload(event) {
  const file = event.target.files[0]
  if (!file) return

  const blobUrl = URL.createObjectURL(file)
  imagenUrl.value = blobUrl  // preview inmediato
  subiendo.value = true

  try {
    const formData = new FormData()
    formData.append('archivo', file)
    const res = await api.post('/publicaciones/upload-imagen', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    URL.revokeObjectURL(blobUrl)
    imagenUrl.value = res.data.url  // URL de Cloudinary
  } catch {
    URL.revokeObjectURL(blobUrl)
    imagenUrl.value = null
    uploadStatus.value = 'error'
  } finally {
    subiendo.value = false
    event.target.value = ''  // reset input
  }
}
```

---

## Pinia stores

### Patrón estándar (Options API style)

```javascript
import { defineStore } from 'pinia'
import api from '../api/index'

export const useProductosStore = defineStore('productos', {
  state: () => ({
    productos: [],
    cargando: false,
    error: null,
  }),

  actions: {
    async cargarProductos() {
      this.cargando = true
      try {
        const res = await api.get('/productos/')
        this.productos = res.data
      } catch (e) {
        this.error = 'Error al cargar productos'
        console.error('❌ Error:', e)
      } finally {
        this.cargando = false
      }
    },

    async crearProducto(datos) {
      const res = await api.post('/productos/', datos)
      this.productos.push(res.data)
      return res.data
    },

    async actualizarProducto(id, datos) {
      const res = await api.put(`/productos/${id}`, datos)
      const idx = this.productos.findIndex(p => p.id === id)
      if (idx !== -1) this.productos[idx] = res.data
      return res.data
    },

    async eliminarProducto(id) {
      await api.delete(`/productos/${id}`)
      this.productos = this.productos.filter(p => p.id !== id)
    },
  },
})
```

### Patrón Composition API (para lógica compleja / WebSocket)

```javascript
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useNotificacionesStore = defineStore('notificaciones', () => {
  const notificaciones = ref([])
  let ws = null
  let activo = false

  function conectar() {
    const token = localStorage.getItem('token')
    const user = JSON.parse(localStorage.getItem('user') || '{}')
    if (!user?.id || !token) return
    activo = true
    _abrir(user.id, token)
  }

  function desconectar() {
    activo = false
    if (ws) { ws.close(); ws = null }
  }

  return { notificaciones, conectar, desconectar }
})
```

### Merge de estado local con API (evitar sobrescribir cambios no guardados)

```javascript
async cargarBorradores(force = false) {
  if (!force && this.borradores.some(p => p.local_created)) {
    return  // preservar cambios locales
  }
  const res = await api.get('/publicaciones/?tab=borradores')
  const apiIds = new Set(res.data.map(p => p.id))
  this.borradores = [
    ...this.borradores.filter(p => !apiIds.has(p.id) && p.local_created),
    ...res.data
  ].sort((a, b) => new Date(b.creado_en) - new Date(a.creado_en))
},
```

### Polling (estado de generación async)

```javascript
async pollEstado(contenidoId, onUpdate) {
  const poll = async () => {
    try {
      const res = await api.get(`/contenido-automatico/${contenidoId}/estado`)
      const { estado, resultado_url } = res.data
      if (onUpdate) onUpdate({ estado, resultado_url })
      if (estado === 'listo' || estado === 'error') this.stopPolling()
    } catch {
      this.stopPolling()
    }
  }
  this.stopPolling()
  poll()  // llamada inmediata
  this.pollingIntervalId = setInterval(poll, 3000)
},

stopPolling() {
  if (this.pollingIntervalId) {
    clearInterval(this.pollingIntervalId)
    this.pollingIntervalId = null
  }
},
```

---

## API (Axios)

### Configuración base (`api/index.js`)

```javascript
import axios from 'axios'

// Instancia principal — endpoints bajo /api/v1
const api = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  headers: { 'Content-Type': 'application/json' },
})
api.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Instancia auth — endpoints bajo /auth (sin prefijo /api/v1)
export const authApi = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  headers: { 'Content-Type': 'application/json' },
})
authApi.interceptors.request.use(config => {
  const token = localStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export default api
```

### Patrón de llamada + manejo de error

```javascript
async function login() {
  error.value = ''
  cargando.value = true
  try {
    const { data } = await authApi.post('/auth/login', {
      email: email.value,
      password: password.value,
    })
    localStorage.setItem('token', data.access_token)
    localStorage.setItem('user', JSON.stringify(data.usuario))
    localStorage.setItem('rol', data.usuario.rol)
    router.push(data.usuario.rol === 'superadmin'
      ? '/superadmin/dashboard'
      : '/negocio/dashboard')
  } catch (e) {
    error.value = e.response?.data?.detail ?? 'Error al iniciar sesión'
  } finally {
    cargando.value = false
  }
}
```

---

## Vue Router

### Definición de rutas con meta

```javascript
const routes = [
  { path: '/',                    component: Landing,         meta: { public: true } },
  { path: '/login',               component: Login,           meta: { public: true } },
  { path: '/negocio/dashboard',   component: NegocioDashboard, meta: { rol: 'negocio' } },
  { path: '/superadmin/dashboard', component: SuperDashboard,  meta: { rol: 'superadmin' } },
]
```

### Navigation guard

```javascript
router.beforeEach((to, _from, next) => {
  const token = localStorage.getItem('token')
  const rol   = localStorage.getItem('rol')

  if (to.meta.public) return token ? next(homeForRol(rol)) : next()
  if (!token)          return next('/login')
  if (to.meta.rol && to.meta.rol !== rol) return next(homeForRol(rol))
  next()
})
```

### Navegación programática

```javascript
router.push('/negocio/mensajes')
router.push({ path: '/negocio/productos', query: { id: producto.id } })
```

---

## WebSocket (notificaciones en tiempo real)

```javascript
const WS_BASE = 'ws://127.0.0.1:8000'
const RECONECTAR_MS = 5000

function _abrir(negocioId, token) {
  ws = new WebSocket(`${WS_BASE}/ws/${negocioId}?token=${token}`)

  ws.onopen    = () => console.info('[WS] Conectado')
  ws.onmessage = ({ data }) => {
    try { _agregar(JSON.parse(data)) }
    catch { console.warn('[WS] Mensaje no parseable:', data) }
  }
  ws.onclose   = () => {
    if (activo) setTimeout(() => _abrir(negocioId, token), RECONECTAR_MS)
  }
  ws.onerror   = (e) => console.error('[WS] Error:', e)
}
```

---

## Convenciones de nombre

| Tipo | Convención | Ejemplo |
|------|-----------|---------|
| Componentes | PascalCase | `MarketplaceGrid.vue` |
| Stores | camelCase con prefijo `use` | `useProductosStore` |
| Rutas de API | kebab-case | `/contenido-automatico` |
| Variables ref | camelCase | `cargando`, `guardando` |
| Eventos emit | kebab-case | `'view'`, `'guardado'` |
| Handlers | camelCase + verbo | `handleFileUpload`, `guardar` |
