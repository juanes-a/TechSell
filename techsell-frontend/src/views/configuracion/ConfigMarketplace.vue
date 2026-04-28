<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useMarketplaceStore } from '../../stores/marketplace'

const marketStore = useMarketplaceStore()

const cookieInput      = ref('')
const perfilInput      = ref('')
const guardandoCookies = ref(false)
const cookieError      = ref('')
const exito            = ref(false)
const confirmarBorrar  = ref(false)
let   exitoTimer       = null

onMounted(() => {
  if (!marketStore.cuenta) marketStore.fetchCuenta()
})

onUnmounted(() => {
  if (exitoTimer) clearTimeout(exitoTimer)
})

async function guardarCookies() {
  cookieError.value = ''
  exito.value = false
  guardandoCookies.value = true
  try {
    await marketStore.guardarCookies(cookieInput.value.trim(), perfilInput.value.trim())
    cookieInput.value = ''
    perfilInput.value = ''
    exito.value = true
    exitoTimer = setTimeout(() => { exito.value = false }, 4000)
  } catch (e) {
    cookieError.value = e.response?.data?.detail || 'Error al guardar cookies'
  } finally {
    guardandoCookies.value = false
  }
}

async function eliminarCookies() {
  if (!confirmarBorrar.value) { confirmarBorrar.value = true; return }
  confirmarBorrar.value = false
  await marketStore.eliminarCookies()
}
</script>

<template>
  <div class="max-w-2xl mx-auto space-y-6">

    <!-- Header -->
    <div>
      <h1 class="text-2xl font-bold text-white flex items-center gap-2">
        <span class="text-2xl">🛒</span> Config. Marketplace
      </h1>
      <p class="text-gray-400 text-sm mt-0.5">
        Conecta tu cuenta de Facebook para publicar en Marketplace automáticamente.
      </p>
    </div>

    <!-- Estado actual -->
    <div class="bg-gray-800 border rounded-2xl p-5"
      :class="marketStore.cuenta?.conectado ? 'border-green-500/30' : 'border-yellow-500/30'">
      <div class="flex items-center gap-4">
        <div class="w-11 h-11 rounded-full flex items-center justify-center shrink-0 text-2xl"
          :class="marketStore.cuenta?.conectado ? 'bg-blue-600/20' : 'bg-yellow-500/10'">
          {{ marketStore.cuenta?.conectado ? '🔵' : '⚠️' }}
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-white font-semibold text-sm">Cuenta de Facebook</p>
          <p v-if="marketStore.cuenta?.conectado" class="text-green-400 text-xs mt-0.5">
            ✅ Conectado{{ marketStore.cuenta.perfil_nombre ? ` · ${marketStore.cuenta.perfil_nombre}` : '' }}
          </p>
          <p v-else class="text-yellow-400 text-xs mt-0.5">
            No conectado — agrega tus cookies para comenzar a publicar
          </p>
        </div>
        <div v-if="marketStore.cuenta?.conectado" class="flex items-center gap-2 shrink-0">
          <span v-if="confirmarBorrar" class="text-xs text-red-300">¿Confirmar?</span>
          <button @click="eliminarCookies"
            :class="confirmarBorrar
              ? 'text-xs text-white bg-red-600 hover:bg-red-500 px-3 py-1.5 rounded-lg transition-colors'
              : 'text-xs text-red-400 hover:text-red-300 px-3 py-1.5 rounded-lg border border-red-500/30 hover:border-red-400/50 transition-colors'">
            {{ confirmarBorrar ? 'Sí, eliminar' : 'Desconectar' }}
          </button>
          <button v-if="confirmarBorrar" @click="confirmarBorrar = false"
            class="text-xs text-gray-500 hover:text-gray-300 px-2 py-1.5 transition-colors">
            Cancelar
          </button>
        </div>
      </div>
    </div>

    <!-- Formulario de cookies -->
    <div class="bg-gray-800 border border-gray-700 rounded-2xl p-5 space-y-4">
      <h2 class="text-white font-semibold text-sm">
        {{ marketStore.cuenta?.conectado ? 'Actualizar cookies' : 'Conectar cuenta' }}
      </h2>

      <!-- Instrucciones -->
      <div class="bg-blue-900/20 border border-blue-500/20 rounded-xl p-3 text-xs text-blue-300 space-y-1">
        <p class="font-semibold">📋 Instrucciones:</p>
        <ol class="list-decimal list-inside space-y-1 text-blue-200/80">
          <li>Instala la extensión <strong>Cookie-Editor</strong> en Chrome/Edge</li>
          <li>Abre <strong>facebook.com</strong> con tu sesión activa</li>
          <li>Haz clic en Cookie-Editor → <strong>Export → Export as JSON</strong></li>
          <li>Pega el JSON copiado en el campo de abajo</li>
        </ol>
      </div>

      <!-- Nombre del perfil -->
      <label class="block">
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Nombre del perfil (opcional)</span>
        <input v-model="perfilInput" type="text" placeholder="Ej: Mi cuenta principal"
          class="mt-1 w-full bg-gray-900 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors placeholder-gray-500 text-sm" />
      </label>

      <!-- Cookies JSON -->
      <label class="block">
        <span class="text-gray-400 text-xs font-medium uppercase tracking-wide">Cookies JSON</span>
        <textarea v-model="cookieInput" rows="6"
          placeholder='[{"name":"c_user","value":"...","domain":".facebook.com","path":"/"}]'
          class="mt-1 w-full bg-gray-900 border border-gray-700 text-white rounded-xl px-4 py-2.5 focus:outline-none focus:border-purple-500 transition-colors placeholder-gray-500 text-xs font-mono resize-none"></textarea>
      </label>

      <!-- Error / éxito -->
      <p v-if="cookieError" class="text-red-400 text-xs">{{ cookieError }}</p>
      <p v-if="exito" class="text-green-400 text-xs">✅ Cookies guardadas correctamente</p>

      <!-- Acción -->
      <div class="flex justify-end">
        <button @click="guardarCookies" :disabled="guardandoCookies || !cookieInput.trim()"
          class="flex items-center gap-2 text-sm font-semibold px-5 py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white rounded-xl transition-colors">
          <span v-if="guardandoCookies" class="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
          {{ guardandoCookies ? 'Guardando...' : 'Guardar cookies' }}
        </button>
      </div>
    </div>

  </div>
</template>
