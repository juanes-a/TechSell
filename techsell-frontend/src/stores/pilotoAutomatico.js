import { defineStore } from 'pinia'
import api from '../api/index'

export const usePilotoAutomaticoStore = defineStore('pilotoAutomatico', {
  state: () => ({
    pilotos: [],
    cargando: false,
    activando: false,
  }),

  actions: {
    async activarPiloto(data) {
      this.activando = true
      try {
        const res = await api.post('/piloto-automatico/activar', data)
        return res.data
      } catch (e) {
        console.error('Error activando piloto:', e)
        throw e
      } finally {
        this.activando = false
      }
    },

    async fetchPilotos() {
      this.cargando = true
      try {
        const res = await api.get('/piloto-automatico/')
        this.pilotos = res.data
      } catch (e) {
        console.error('Error cargando pilotos:', e)
      } finally {
        this.cargando = false
      }
    },

    async getPiloto(id) {
      try {
        const res = await api.get(`/piloto-automatico/${id}`)
        return res.data
      } catch (e) {
        console.error('Error obteniendo piloto:', e)
        throw e
      }
    },

    async pausarPiloto(id) {
      try {
        const res = await api.patch(`/piloto-automatico/${id}/pausar`)
        // Update local state
        const idx = this.pilotos.findIndex(p => p.id === id)
        if (idx !== -1) {
          this.pilotos[idx] = res.data
        }
        return res.data
      } catch (e) {
        console.error('Error pausando piloto:', e)
        throw e
      }
    },

    async reactivarPiloto(id) {
      try {
        const res = await api.patch(`/piloto-automatico/${id}/reactivar`)
        // Update local state
        const idx = this.pilotos.findIndex(p => p.id === id)
        if (idx !== -1) {
          this.pilotos[idx] = res.data
        }
        return res.data
      } catch (e) {
        console.error('Error reactivando piloto:', e)
        throw e
      }
    },

    async eliminarPiloto(id) {
      try {
        await api.delete(`/piloto-automatico/${id}`)
        this.pilotos = this.pilotos.filter(p => p.id !== id)
      } catch (e) {
        console.error('Error eliminando piloto:', e)
        throw e
      }
    },
  },
})
