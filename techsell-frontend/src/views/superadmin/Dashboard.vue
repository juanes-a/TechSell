<script setup>
import { ref, onMounted } from 'vue'
import api from '../../api/index'
import { authApi } from '../../api/index'

const stats = ref({ total_productos: 0, total_publicaciones: 0, mensajes_pendientes: 0, vendidos_mes: 0 })
const totalNegocios = ref(0)
const negociosActivos = ref(0)
const cargando = ref(true)

onMounted(async () => {
  try {
    const [statsRes, negociosRes] = await Promise.all([
      api.get('/dashboard/stats'),
      authApi.get('/auth/negocios'),
    ])
    stats.value = negociosRes.data  // reuse shape doesn't apply — use stats endpoint
    stats.value = statsRes.data
    totalNegocios.value = negociosRes.data.length
    negociosActivos.value = negociosRes.data.filter(n => n.activo).length
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <div>
    <h1 class="text-2xl font-bold text-white mb-2">Dashboard ⚡</h1>
    <p class="text-gray-500 text-sm mb-8">Panel de administración global</p>

    <h2 class="text-gray-400 text-xs uppercase tracking-widest mb-3">Negocios</h2>
    <div class="grid grid-cols-3 gap-4 mb-8">
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Total negocios</div>
        <div class="text-3xl font-bold text-purple-400">{{ cargando ? '…' : totalNegocios }}</div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Activos</div>
        <div class="text-3xl font-bold text-green-400">{{ cargando ? '…' : negociosActivos }}</div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Inactivos</div>
        <div class="text-3xl font-bold text-red-400">{{ cargando ? '…' : totalNegocios - negociosActivos }}</div>
      </div>
    </div>

    <h2 class="text-gray-400 text-xs uppercase tracking-widest mb-3">Totales globales</h2>
    <div class="grid grid-cols-4 gap-4">
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Productos activos</div>
        <div class="text-3xl font-bold text-purple-400">{{ cargando ? '…' : stats.total_productos }}</div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Publicaciones live</div>
        <div class="text-3xl font-bold text-green-400">{{ cargando ? '…' : stats.total_publicaciones }}</div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Mensajes pendientes</div>
        <div class="text-3xl font-bold text-yellow-400">{{ cargando ? '…' : stats.mensajes_pendientes }}</div>
      </div>
      <div class="bg-gray-800 rounded-xl p-6 border border-gray-700">
        <div class="text-gray-400 text-sm mb-2">Vendidos este mes</div>
        <div class="text-3xl font-bold text-red-400">{{ cargando ? '…' : stats.vendidos_mes }}</div>
      </div>
    </div>
  </div>
</template>
