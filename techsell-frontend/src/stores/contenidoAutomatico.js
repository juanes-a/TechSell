import { defineStore } from 'pinia'
import api from '../api/index'

export const useContenidoAutomaticoStore = defineStore('contenidoAutomatico', {
  state: () => ({
    contenidos: [],
    contenidosParaPublicar: [],
    cargando: false,
    generandoPrompt: false,
    generandoContenido: false,
    publicando: false,
    pollingIntervalId: null,
  }),

  actions: {
    async generarPrompt(ideaUsuario, productoId, modo = 'llamativo') {
      this.generandoPrompt = true
      try {
        const res = await api.post('/contenido-automatico/generar-prompt', {
          idea_usuario: ideaUsuario,
          producto_id: productoId,
          modo,
        })
        return res.data.prompt_generado
      } catch (e) {
        console.error('Error generando prompt:', e)
        throw e
      } finally {
        this.generandoPrompt = false
      }
    },

    async generarContenido(data) {
      this.generandoContenido = true
      try {
        const res = await api.post('/contenido-automatico/generar', data)
        return res.data
      } catch (e) {
        console.error('Error generando contenido:', e)
        throw e
      } finally {
        this.generandoContenido = false
      }
    },

    async pollEstado(contenidoId, onUpdate) {
      // Poll every 3 seconds until estado is "listo" or "error"
      const poll = async () => {
        try {
          const res = await api.get(`/contenido-automatico/${contenidoId}/estado`)
          const { estado, resultado_url, error_mensaje, costo_usd } = res.data

          if (onUpdate) {
            onUpdate({ estado, resultado_url, error_mensaje, costo_usd })
          }

          // Stop polling if done
          if (estado === 'listo' || estado === 'error') {
            this.stopPolling()
          }
        } catch (e) {
          console.error('Error polling estado:', e)
          this.stopPolling()
        }
      }

      // Start polling
      this.stopPolling() // Clear any existing interval
      poll() // Call immediately
      this.pollingIntervalId = setInterval(poll, 3000)
    },

    stopPolling() {
      if (this.pollingIntervalId) {
        clearInterval(this.pollingIntervalId)
        this.pollingIntervalId = null
      }
    },

    async fetchHistorial() {
      this.cargando = true
      try {
        const res = await api.get('/contenido-automatico/')
        this.contenidos = res.data
      } catch (e) {
        console.error('Error cargando historial:', e)
      } finally {
        this.cargando = false
      }
    },

    async aprobarContenido(contenidoId) {
      try {
        const res = await api.post(`/contenido-automatico/${contenidoId}/aprobar`)
        // Update local state
        const idx = this.contenidos.findIndex(c => c.id === contenidoId)
        if (idx !== -1) {
          this.contenidos[idx] = res.data
        }
        return res.data
      } catch (e) {
        console.error('Error aprobando contenido:', e)
        throw e
      }
    },

    async eliminarContenido(contenidoId) {
      try {
        await api.delete(`/contenido-automatico/${contenidoId}`)
        this.contenidos = this.contenidos.filter(c => c.id !== contenidoId)
        this.contenidosParaPublicar = this.contenidosParaPublicar.filter(c => c.id !== contenidoId)
      } catch (e) {
        console.error('Error eliminando contenido:', e)
        throw e
      }
    },

    async fetchParaPublicar() {
      this.cargando = true
      try {
        const res = await api.get('/contenido-automatico/para-publicar')
        this.contenidosParaPublicar = res.data
      } catch (e) {
        console.error('Error cargando contenidos para publicar:', e)
      } finally {
        this.cargando = false
      }
    },

    async publicarContenido(contenidoId, plataformas) {
      this.publicando = true
      try {
        const res = await api.post(`/contenido-automatico/${contenidoId}/publicar`, {
          plataformas
        })
        // Refresh the list
        await this.fetchParaPublicar()
        return res.data
      } catch (e) {
        console.error('Error publicando contenido:', e)
        throw e
      } finally {
        this.publicando = false
      }
    },

    async descartarContenido(contenidoId) {
      try {
        await api.delete(`/contenido-automatico/${contenidoId}`)
        this.contenidosParaPublicar = this.contenidosParaPublicar.filter(c => c.id !== contenidoId)
      } catch (e) {
        console.error('Error descartando contenido:', e)
        throw e
      }
    },

    async reintentarGeneracion(contenidoId) {
      try {
        // TODO: Implement retry logic if needed
        console.log('Reintentar generación:', contenidoId)
      } catch (e) {
        console.error('Error reintentando generación:', e)
        throw e
      }
    },
  },
})
