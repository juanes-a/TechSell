import { defineStore } from 'pinia'
import api from '../api'

export const useAgenteMensajesStore = defineStore('agenteMensajes', {
  state: () => ({
    config: null,
    logs: [],
    cargando: false,
    sincronizando: false,       // any platform running
    plataformaActiva: null,     // 'fb' | 'ig' | 'ambas' | null
    guardando: false,
    error: null,
    jobActual: null,
    inputPendiente: null,       // { jobId, tipo, mensaje, screenshotB64 }
  }),

  getters: {
    fbConectado: (state) => state.config?.fb_disponible ?? false,
    igConectado: (state) => state.config?.ig_conectado ?? false,
    algoPendiente: (state) => state.sincronizando || state.guardando,
    fbSincronizando: (state) => state.sincronizando && (state.plataformaActiva === 'fb' || state.plataformaActiva === 'ambas'),
    igSincronizando: (state) => state.sincronizando && (state.plataformaActiva === 'ig' || state.plataformaActiva === 'ambas'),
    logsHoy: (state) => {
      const hoy = new Date().toDateString()
      return state.logs.filter(l => l.iniciado_en && new Date(l.iniciado_en).toDateString() === hoy)
    },
  },

  actions: {
    async fetchConfig() {
      this.cargando = true
      this.error = null
      try {
        const [configRes, mktRes] = await Promise.all([
          api.get('/agente/config'),
          api.get('/marketplace/cuenta').catch(() => ({ data: { conectado: false } })),
        ])
        this.config = {
          ...configRes.data,
          fb_disponible: mktRes.data?.conectado ?? false,
        }
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al cargar configuración'
      } finally {
        this.cargando = false
      }
    },

    async guardarConfig(datos) {
      this.guardando = true
      this.error = null
      try {
        await api.put('/agente/config', datos)
        await this.fetchConfig()
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al guardar configuración'
        throw e
      } finally {
        this.guardando = false
      }
    },

    async guardarIgCookies(cookiesJson, perfilNombre) {
      this.guardando = true
      this.error = null
      try {
        await api.post('/agente/ig/cookies', {
          cookies_json: cookiesJson,
          perfil_nombre: perfilNombre,
        })
        await this.fetchConfig()
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al guardar cookies de Instagram'
        throw e
      } finally {
        this.guardando = false
      }
    },

    async guardarFbPin(pin) {
      this.guardando = true
      this.error = null
      try {
        await api.post('/agente/fb/pin', { pin })
        await this.fetchConfig()
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al guardar el PIN'
        throw e
      } finally {
        this.guardando = false
      }
    },

    async eliminarFbPin() {
      this.guardando = true
      try {
        await api.delete('/agente/fb/pin')
        await this.fetchConfig()
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al eliminar el PIN'
        throw e
      } finally {
        this.guardando = false
      }
    },

    async eliminarIgCookies() {
      this.guardando = true
      try {
        await api.delete('/agente/ig/cookies')
        await this.fetchConfig()
      } catch (e) {
        this.error = e.response?.data?.detail || 'Error al eliminar cookies'
        throw e
      } finally {
        this.guardando = false
      }
    },

    async sincronizar(plataforma = null) {
      this.sincronizando = true
      this.plataformaActiva = plataforma || 'ambas'
      this.error = null
      try {
        const params = plataforma ? { plataforma } : {}
        const { data } = await api.post('/agente/sincronizar', null, { params })
        this.jobActual = data.job_id
        return this._pollJob(data.job_id)
      } catch (e) {
        this.sincronizando = false
        this.plataformaActiva = null
        this.error = e.response?.data?.detail || 'Error al iniciar sincronización'
        throw e
      }
    },

    async _pollJob(jobId) {
      const MAX = 600  // up to 20 min (covers human-in-the-loop waits)
      let intentos = 0
      return new Promise((resolve, reject) => {
        const check = async () => {
          if (intentos++ > MAX) {
            this.sincronizando = false
            this.plataformaActiva = null
            return reject(new Error('Tiempo de espera agotado'))
          }
          try {
            const { data } = await api.get(`/agente/estado/${jobId}`)

            if (data.estado === 'esperando_input') {
              this.inputPendiente = {
                jobId,
                tipo:          data.tipo_input,
                mensaje:       data.mensaje,
                screenshotB64: data.screenshot_b64 || null,
              }
              setTimeout(check, 2000)
              return
            }

            if (this.inputPendiente) this.inputPendiente = null

            if (data.estado === 'completado') {
              this.sincronizando = false
              this.plataformaActiva = null
              this.jobActual = null
              await this.fetchLogs()
              return resolve(data)
            }
            if (data.estado === 'error') {
              this.sincronizando = false
              this.plataformaActiva = null
              this.jobActual = null
              this.error = data.mensaje
              return reject(new Error(data.mensaje))
            }
            setTimeout(check, 2000)
          } catch {
            this.sincronizando = false
            this.plataformaActiva = null
            reject(new Error('Error de conexión'))
          }
        }
        check()
      })
    },

    async responderInput(jobId, valor) {
      await api.post(`/agente/input/${jobId}`, { valor })
      this.inputPendiente = null
    },

    async fetchLogs() {
      try {
        const { data } = await api.get('/agente/logs', { params: { limite: 200 } })
        this.logs = data
      } catch {}
    },
  },
})
