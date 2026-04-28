import { defineStore } from 'pinia'
import api from '../api/index'

export const useProductosStore = defineStore('productos', {
    state: () => ({
    productos: [],
    cargando: false,
    error: null,
    ultimaRespuesta: null,  // {status, count, url} for debugging
    apiStatus: 'unknown'    // 'ok', 'error', 'noauth', 'empty'
  }),

  actions: {
    async cargarProductos() {
      this.cargando = true
      try {
        console.log('🔄 Fetching productos from:', api.defaults.baseURL + '/productos/')
        const res = await api.get('/productos/')
        this.productos = Array.isArray(res.data) ? res.data : []
        this.ultimaRespuesta = {
          status: res.status,
          count: this.productos.length,
          timestamp: new Date().toISOString()
        }
        this.error = null
        this.apiStatus = this.productos.length === 0 ? 'empty' : 'ok'
        
        console.log('✅ Productos OK:', this.productos.length, 'Status:', res.status)
        if (this.productos.length > 0) {
          console.log('📸 Ejemplo:', {
            fotos: this.productos[0]?.fotos,
            foto_principal: this.productos[0]?.foto_principal
          })
        }
      } catch (e) {
        this.error = e.response?.data?.detail || e.message || 'Error desconocido'
        this.apiStatus = e.response?.status === 401 ? 'noauth' : 'error'
        this.ultimaRespuesta = {
          status: e.response?.status,
          url: e.config?.url,
          error: this.error
        }
        console.error('❌ Productos fetch failed:', {
          status: e.response?.status,
          data: e.response?.data,
          message: e.message
        })
        // this.error already set above
        // console.error already enhanced above
      } finally {
        this.cargando = false
      }
    },

    async crearProducto(datos, fotosArchivos = []) {
      const fd = new FormData()
      fd.append('nombre', datos.nombre)
      fd.append('categoria_id', datos.categoria_id ?? '')
      fd.append('marca', datos.marca ?? '')
      fd.append('modelo', datos.modelo ?? '')
      fd.append('precio', datos.precio.toString())
      fd.append('precio_negociable', datos.precio_negociable.toString())
      if (datos.precio_minimo !== undefined && datos.precio_minimo !== null && datos.precio_minimo !== '') {
        fd.append('precio_minimo', datos.precio_minimo.toString())
      }
      if (datos.descripcion_tecnica) {
        fd.append('descripcion_tecnica', datos.descripcion_tecnica)
      }
      
      for (let foto of fotosArchivos) {
        fd.append('archivos', foto)
      }
      
      const res = await api.post('/productos/', fd, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })
      this.productos.push(res.data)
      return res.data
    },

    async actualizarProducto(id, datos) {
      const res = await api.put(`/productos/${id}`, datos)
      const idx = this.productos.findIndex(p => p.id === id)
      if (idx !== -1) this.productos[idx] = res.data
      return res.data
    },

    async eliminarProducto(id) {
      await api.delete(`/productos/${id}`)
      this.productos = this.productos.filter(p => p.id !== id)
    },

    refresh() {
      return this.cargarProductos()
    }
  }
})
