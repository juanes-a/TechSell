import { defineStore } from 'pinia'
import api from '../api/index'

export const useCategoriasStore = defineStore('categorias', {
  state: () => ({
    categorias: [],
    cargando: false,
  }),

  actions: {
    async cargarCategorias() {
      this.cargando = true
      try {
        const res = await api.get('/categorias/')
        this.categorias = res.data
      } finally {
        this.cargando = false
      }
    },

    async crearCategoria(datos) {
      const res = await api.post('/categorias/', datos)
      this.categorias.push(res.data)
      return res.data
    },

    async eliminarCategoria(id) {
      await api.delete(`/categorias/${id}`)
      this.categorias = this.categorias.filter(c => c.id !== id)
    },
  },
})
