import { defineStore } from 'pinia'
import api from '../api/index'

export const useMarketplaceStore = defineStore('marketplace', {
  state: () => ({
    historial:  [],
    cuenta:     null,   // { conectado, perfil_nombre, actualizado_en }
    mejorando:  false,
    cargando:   false,
    camposCategoria: {},  // cache: nombre -> { campos, aprendidos }
  }),

  actions: {
    // ── Cuenta ────────────────────────────────────────────────
    async fetchCuenta() {
      const res = await api.get('/marketplace/cuenta')
      this.cuenta = res.data
    },

    async guardarCookies(cookiesJson, perfilNombre = '') {
      await api.post('/marketplace/cuenta/cookies', {
        cookies_json: cookiesJson,
        perfil_nombre: perfilNombre,
      })
      await this.fetchCuenta()
    },

    async eliminarCookies() {
      await api.delete('/marketplace/cuenta/cookies')
      this.cuenta = { conectado: false, perfil_nombre: null }
    },

    // ── Historial (BD) ────────────────────────────────────────
    async fetchHistorial() {
      this.cargando = true
      try {
        const res = await api.get('/marketplace/publicaciones')
        this.historial = res.data
      } finally {
        this.cargando = false
      }
    },

    // ── Publicar ──────────────────────────────────────────────
    async publicar(datos, infoProducto) {
      const res = await api.post('/marketplace/publicar', {
        ...datos,
        producto_nombre: infoProducto.nombre,
        foto_url: infoProducto.fotoUrl || '',
      })
      // Optimistic local insert
      this.historial.unshift({
        id: res.data.publicacion_id,
        productoNombre: infoProducto.nombre,
        productoPrecio: infoProducto.precio,
        fotoUrl: infoProducto.fotoUrl,
        fecha: new Date().toISOString(),
        estado: 'publicando',
        jobId: res.data.job_id,
        error: null,
      })
      return res.data.job_id
    },

    async pollEstado(jobId) {
      const res = await api.get(`/marketplace/estado/${jobId}`)
      const entrada = this.historial.find(h => h.jobId === jobId)
      if (entrada) {
        if (res.data.estado === 'completado') entrada.estado = 'publicado'
        else if (res.data.estado === 'error') {
          entrada.estado = 'error'
          entrada.error = res.data.mensaje
        }
      }
      return res.data
    },

    // ── Campos dinámicos ──────────────────────────────────────
    async fetchCamposCategoria(nombre) {
      if (this.camposCategoria[nombre]) return this.camposCategoria[nombre]
      try {
        const res = await api.get(`/marketplace/categorias/${encodeURIComponent(nombre)}/campos`)
        this.camposCategoria[nombre] = res.data
        return res.data
      } catch {
        return { campos: [], aprendidos: false }
      }
    },

    async guardarCamposCategoria(nombre, campos) {
      await api.post(`/marketplace/categorias/${encodeURIComponent(nombre)}/campos`, { campos })
      this.camposCategoria[nombre] = { campos, aprendidos: true }
    },

    // ── Eliminar ──────────────────────────────────────────────
    async eliminar(id) {
      await api.delete(`/marketplace/publicaciones/${id}`)
      const idx = this.historial.findIndex(h => h.id === id)
      if (idx !== -1) this.historial.splice(idx, 1)
    },

    // ── IA ────────────────────────────────────────────────────
    async mejorarConIA(datos) {
      this.mejorando = true
      try {
        const res = await api.post('/marketplace/mejorar-con-ia', datos)
        return res.data
      } finally {
        this.mejorando = false
      }
    },
  },
})
