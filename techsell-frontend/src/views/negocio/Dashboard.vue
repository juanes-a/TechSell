<script setup>
import { ref, onMounted } from 'vue'
import api from '../../api/index'

const stats = ref({ total_productos: 0, total_publicaciones: 0, mensajes_pendientes: 0, vendidos_mes: 0 })
const cargando = ref(true)

onMounted(async () => {
  try {
    const { data } = await api.get('/dashboard/stats')
    stats.value = data
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <div>
    <h1 class="text-2xl font-bold text-white mb-6">Dashboard ⚡</h1>
    <div class="grid grid-cols-4 gap-4">
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Productos activos</div>
        <div class="text-3xl font-bold text-purple-400">
          {{ cargando ? '…' : stats.total_productos }}
        </div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Publicaciones live</div>
        <div class="text-3xl font-bold text-green-400">
          {{ cargando ? '…' : stats.total_publicaciones }}
        </div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Mensajes pendientes</div>
        <div class="text-3xl font-bold text-yellow-400">
          {{ cargando ? '…' : stats.mensajes_pendientes }}
        </div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Vendidos este mes</div>
        <div class="text-3xl font-bold text-red-400">
          {{ cargando ? '…' : stats.vendidos_mes }}
        </div>
      </div>
    </div>
  </div>
</template>
