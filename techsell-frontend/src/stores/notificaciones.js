import { defineStore } from 'pinia'
import { ref } from 'vue'

// En producción VITE_API_URL = https://api.techsell.co → WS = wss://api.techsell.co
const _apiBase = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const WS_BASE  = _apiBase.replace(/^http/, 'ws')
const RECONECTAR_MS = 5000
const AUTOCIERRE_MS = 8000

export const useNotificacionesStore = defineStore('notificaciones', () => {
  const notificaciones = ref([])   // [{ id, tipo, mensaje, conversacion_id, cliente, producto, ts }]

  let ws        = null
  let contador  = 0
  let activo    = false   // impide reconexión tras logout

  // ── Conexión ────────────────────────────────────────────────────────
  function conectar() {
    const user   = (() => { try { return JSON.parse(localStorage.getItem('user') || '{}') } catch { return {} } })()
    const token  = sessionStorage.getItem('token')
    const negocioId = user?.id

    if (!negocioId || !token) return

    activo = true
    _abrir(negocioId, token)
  }

  function _abrir(negocioId, token) {
    if (!activo) return

    ws = new WebSocket(`${WS_BASE}/ws/${negocioId}?token=${token}`)

    ws.onopen = () => {
      console.info('[WS] Conectado — negocio', negocioId)
    }

    ws.onmessage = ({ data }) => {
      try {
        _agregar(JSON.parse(data))
      } catch {
        console.warn('[WS] Mensaje no parseable:', data)
      }
    }

    ws.onclose = () => {
      console.info('[WS] Desconectado')
      if (activo) {
        setTimeout(() => _abrir(negocioId, token), RECONECTAR_MS)
      }
    }

    ws.onerror = () => {
      // onclose se dispara después, que maneja la reconexión
    }
  }

  function desconectar() {
    activo = false
    if (ws) {
      ws.close()
      ws = null
    }
  }

  // ── Notificaciones ────────────────────────────────────────────────
  function _agregar(datos) {
    const id   = ++contador
    const notif = { id, ts: Date.now(), ...datos }
    notificaciones.value.push(notif)

    // Auto-cierre
    setTimeout(() => cerrar(id), AUTOCIERRE_MS)

    // Vibración (móvil)
    if ('vibrate' in navigator) navigator.vibrate([150, 80, 150])

    // Sonido (ding suave)
    _ding()
  }

  function cerrar(id) {
    notificaciones.value = notificaciones.value.filter(n => n.id !== id)
  }

  function _ding() {
    try {
      const ctx  = new AudioContext()
      const osc  = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.type = 'sine'
      osc.frequency.setValueAtTime(880, ctx.currentTime)
      osc.frequency.exponentialRampToValueAtTime(660, ctx.currentTime + 0.15)
      gain.gain.setValueAtTime(0.25, ctx.currentTime)
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5)
      osc.start(ctx.currentTime)
      osc.stop(ctx.currentTime + 0.5)
    } catch { /* AudioContext no disponible */ }
  }

  return { notificaciones, conectar, desconectar, cerrar }
})
