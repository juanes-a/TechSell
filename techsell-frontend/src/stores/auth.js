import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useAuthStore = defineStore('auth', () => {
  // access_token → sessionStorage (no persiste entre pestañas/reinicios)
  // refresh_token → localStorage  (permite renovar sesión tras recargar)
  const token        = ref(sessionStorage.getItem('token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')
  const user         = ref((() => {
    try { return JSON.parse(localStorage.getItem('user') || '{}') } catch { return {} }
  })())
  const rol = ref(localStorage.getItem('rol') || '')

  const inicial = computed(() => (user.value.nombre?.[0] ?? 'U').toUpperCase())

  function setAuth(data) {
    token.value        = data.access_token
    refreshToken.value = data.refresh_token
    user.value         = data.usuario
    rol.value          = data.usuario.rol
    sessionStorage.setItem('token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    localStorage.setItem('user', JSON.stringify(data.usuario))
    localStorage.setItem('rol', data.usuario.rol)
  }

  function setAccessToken(newToken) {
    token.value = newToken
    sessionStorage.setItem('token', newToken)
  }

  function clearAuth() {
    token.value        = ''
    refreshToken.value = ''
    user.value         = {}
    rol.value          = ''
    sessionStorage.removeItem('token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
    localStorage.removeItem('rol')
  }

  return { token, refreshToken, user, rol, inicial, setAuth, setAccessToken, clearAuth }
})
