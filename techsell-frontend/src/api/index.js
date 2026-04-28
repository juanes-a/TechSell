import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' }
})

// Adjunta el token JWT a cada request automáticamente
api.interceptors.request.use(config => {
  const token = sessionStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Instancia separada para endpoints /auth (sin prefijo /api/v1)
export const authApi = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' }
})

authApi.interceptors.request.use(config => {
  const token = sessionStorage.getItem('token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// ── Auto-renovación de access_token en 401 ──────────────────────────────────
let _refreshing = false
let _refreshQueue = []

function _processQueue(error, token = null) {
  _refreshQueue.forEach(({ resolve, reject }) => error ? reject(error) : resolve(token))
  _refreshQueue = []
}

api.interceptors.response.use(
  res => res,
  async error => {
    const original = error.config
    if (error.response?.status !== 401 || original._retry) {
      return Promise.reject(error)
    }

    const refreshToken = localStorage.getItem('refresh_token')
    if (!refreshToken) {
      // Sin refresh token — forzar logout
      sessionStorage.removeItem('token')
      localStorage.removeItem('refresh_token')
      window.location.href = '/login'
      return Promise.reject(error)
    }

    if (_refreshing) {
      // Encolar requests mientras se renueva
      return new Promise((resolve, reject) => {
        _refreshQueue.push({ resolve, reject })
      }).then(token => {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      })
    }

    original._retry = true
    _refreshing = true

    try {
      const { data } = await authApi.post('/auth/refresh', { refresh_token: refreshToken })
      const newToken = data.access_token
      sessionStorage.setItem('token', newToken)
      // Actualizar el store si está disponible (evita importar Pinia directamente aquí)
      api.defaults.headers.common['Authorization'] = `Bearer ${newToken}`
      _processQueue(null, newToken)
      original.headers.Authorization = `Bearer ${newToken}`
      return api(original)
    } catch (refreshError) {
      _processQueue(refreshError)
      sessionStorage.removeItem('token')
      localStorage.removeItem('refresh_token')
      window.location.href = '/login'
      return Promise.reject(refreshError)
    } finally {
      _refreshing = false
    }
  }
)

export default api