<script setup>
import { ref, onMounted } from 'vue'
import { authApi } from '../../api/index'

const negocios = ref([])
const cargando = ref(false)
const error = ref('')
const mostrarModal = ref(false)
const guardando = ref(false)

const form = ref({ nombre: '', email: '', password: '' })

async function cargar() {
  cargando.value = true
  try {
    const { data } = await authApi.get('/auth/negocios')
    negocios.value = data
  } catch {
    error.value = 'Error al cargar negocios'
  } finally {
    cargando.value = false
  }
}

async function crear() {
  if (!form.value.nombre || !form.value.email || !form.value.password) return
  guardando.value = true
  error.value = ''
  try {
    const { data } = await authApi.post('/auth/register', {
      ...form.value,
      rol: 'negocio',
    })
    negocios.value.unshift(data)
    mostrarModal.value = false
    form.value = { nombre: '', email: '', password: '' }
  } catch (e) {
    error.value = e.response?.data?.detail ?? 'Error al crear negocio'
  } finally {
    guardando.value = false
  }
}

async function desactivar(id) {
  if (!confirm('¿Desactivar este negocio? No podrá iniciar sesión.')) return
  try {
    const { data } = await authApi.patch(`/auth/negocios/${id}/desactivar`, {})
    const idx = negocios.value.findIndex(n => n.id === id)
    if (idx !== -1) negocios.value[idx] = data
  } catch {
    alert('Error al desactivar')
  }
}

onMounted(cargar)
</script>

<template>
  <div>
    <!-- Header -->
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-white">🏢 Negocios</h1>
      <button @click="mostrarModal = true"
        class="bg-purple-600 hover:bg-purple-500 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-colors">
        + Crear negocio
      </button>
    </div>

    <!-- Tabla -->
    <div class="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden">
      <div v-if="cargando" class="text-gray-400 text-center py-12">Cargando...</div>
      <div v-else-if="negocios.length === 0" class="text-gray-400 text-center py-12">
        No hay negocios registrados aún.
      </div>
      <table v-else class="w-full text-sm">
        <thead>
          <tr class="border-b border-gray-700 text-gray-400 text-left">
            <th class="px-6 py-3 font-medium">Nombre</th>
            <th class="px-6 py-3 font-medium">Email</th>
            <th class="px-6 py-3 font-medium">Creado</th>
            <th class="px-6 py-3 font-medium">Estado</th>
            <th class="px-6 py-3 font-medium"></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="negocio in negocios" :key="negocio.id"
            class="border-b border-gray-700 last:border-0 hover:bg-gray-750 transition-colors">
            <td class="px-6 py-4 text-white font-medium">{{ negocio.nombre }}</td>
            <td class="px-6 py-4 text-gray-400">{{ negocio.email }}</td>
            <td class="px-6 py-4 text-gray-500">{{ new Date(negocio.creado_en).toLocaleDateString('es-CO') }}</td>
            <td class="px-6 py-4">
              <span :class="negocio.activo
                ? 'bg-green-500/15 text-green-400'
                : 'bg-red-500/15 text-red-400'"
                class="px-2.5 py-1 rounded-full text-xs font-semibold">
                {{ negocio.activo ? 'Activo' : 'Inactivo' }}
              </span>
            </td>
            <td class="px-6 py-4 text-right">
              <button v-if="negocio.activo"
                @click="desactivar(negocio.id)"
                class="text-xs text-gray-400 hover:text-red-400 transition-colors">
                Desactivar
              </button>
              <span v-else class="text-xs text-gray-600">—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Modal crear -->
    <div v-if="mostrarModal" class="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
      <div class="bg-gray-800 rounded-2xl p-6 w-full max-w-md border border-gray-700">
        <h2 class="text-white font-bold text-lg mb-5">Nuevo negocio</h2>
        <div class="flex flex-col gap-3">
          <input v-model="form.nombre" placeholder="Nombre del negocio"
            class="bg-gray-700 text-white rounded-xl px-4 py-2.5 text-sm outline-none border border-gray-600 focus:border-purple-500" />
          <input v-model="form.email" type="email" placeholder="Email"
            class="bg-gray-700 text-white rounded-xl px-4 py-2.5 text-sm outline-none border border-gray-600 focus:border-purple-500" />
          <input v-model="form.password" type="password" placeholder="Contraseña temporal"
            class="bg-gray-700 text-white rounded-xl px-4 py-2.5 text-sm outline-none border border-gray-600 focus:border-purple-500" />
          <div v-if="error" class="bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-2.5 text-red-400 text-sm">
            {{ error }}
          </div>
        </div>
        <div class="flex gap-3 mt-5">
          <button @click="mostrarModal = false; error = ''"
            class="flex-1 bg-gray-700 hover:bg-gray-600 text-white rounded-xl py-2.5 text-sm font-semibold transition-all">
            Cancelar
          </button>
          <button @click="crear" :disabled="guardando"
            class="flex-1 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white rounded-xl py-2.5 text-sm font-semibold transition-all">
            {{ guardando ? 'Creando...' : 'Crear' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
