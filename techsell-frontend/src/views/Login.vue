<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '../api/index'
import { useAuthStore } from '../stores/auth'

const router    = useRouter()
const authStore = useAuthStore()
const email     = ref('')
const password  = ref('')
const error     = ref('')
const cargando  = ref(false)

async function login() {
  error.value = ''
  cargando.value = true
  try {
    const { data } = await authApi.post('/auth/login', {
      email: email.value,
      password: password.value,
    })
    authStore.setAuth(data)
    router.push(data.usuario.rol === 'superadmin' ? '/superadmin/dashboard' : '/negocio/dashboard')
  } catch (e) {
    error.value = e.response?.data?.detail ?? 'Error al iniciar sesión'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <div class="min-h-screen bg-gray-950 flex items-center justify-center px-4">
    <div class="w-full max-w-sm">

      <div class="text-center mb-8">
        <div class="text-3xl font-extrabold tracking-tight text-white mb-1">
          Tech<span class="text-purple-400">Sell</span>
        </div>
        <p class="text-gray-500 text-sm">Panel de administración</p>
      </div>

      <div class="bg-gray-900 border border-gray-800 rounded-2xl p-8">
        <h2 class="text-white font-bold text-xl mb-6">Iniciar sesión</h2>

        <form @submit.prevent="login" class="flex flex-col gap-4">
          <div class="flex flex-col gap-1.5">
            <label class="text-gray-400 text-sm font-medium">Email</label>
            <input
              v-model="email"
              type="email"
              required
              autocomplete="email"
              placeholder="admin@techsell.com"
              class="bg-gray-800 border border-gray-700 rounded-xl px-4 py-2.5 text-white text-sm placeholder-gray-600 focus:outline-none focus:border-purple-500 transition-colors"
            />
          </div>

          <div class="flex flex-col gap-1.5">
            <label class="text-gray-400 text-sm font-medium">Contraseña</label>
            <input
              v-model="password"
              type="password"
              required
              autocomplete="current-password"
              placeholder="••••••••"
              class="bg-gray-800 border border-gray-700 rounded-xl px-4 py-2.5 text-white text-sm placeholder-gray-600 focus:outline-none focus:border-purple-500 transition-colors"
            />
          </div>

          <div v-if="error" class="bg-red-500/10 border border-red-500/30 rounded-xl px-4 py-2.5 text-red-400 text-sm">
            {{ error }}
          </div>

          <button
            type="submit"
            :disabled="cargando"
            class="mt-2 py-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold text-sm transition-colors"
          >
            {{ cargando ? 'Ingresando...' : 'Iniciar sesión' }}
          </button>
        </form>
      </div>

      <p class="text-center mt-6 text-gray-600 text-sm">
        <router-link to="/" class="hover:text-gray-400 transition-colors">← Volver al inicio</router-link>
      </p>

    </div>
  </div>
</template>
