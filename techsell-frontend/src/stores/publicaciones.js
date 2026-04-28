import { defineStore } from 'pinia'
import api from '../api/index'

export const usePublicacionesStore = defineStore('publicaciones', {
  state: () => ({
    publicaciones:         [],   // tab=publicadas
    borradores:            [],   // tab=borradores
    programadas:           [],   // tab=programadas
    stories:               [],   // tipo_publicacion=story (all estados)
    cargando:              false,
    cargandoBorradores:    false,
    cargandoProgramadas:   false,
    cargandoStories:       false,
    generando:             false,
  }),

  actions: {
    async cargarPublicaciones() {
      this.cargando = true
      try {
        const res = await api.get('/publicaciones/?tab=publicadas')
        this.publicaciones = res.data
      } finally {
        this.cargando = false
      }
    },

async cargarBorradores(force = false) {
      // Si recién generamos localmente, no sobreescribir inmediatamente
      if (!force && this.borradores.some(p => p.estado === 'borrador' || p.local_created)) {
        console.log('⏳ Skip reload borradores (preserve local)');
        return;
      }
      
      console.log('🔄 Force reload borradores API');
      this.cargandoBorradores = true
      try {
        const res = await api.get('/publicaciones/?tab=borradores')
        console.log('📥 API borradores response:', res.data.length);
        
        // MERGE: Preserva borradores locales no sincronizados + actualiza desde API
        const apiIds = new Set(res.data.map(p => p.id));
        this.borradores = [
          ...this.borradores.filter(p => !apiIds.has(p.id) && (p.local_created || p.estado === 'borrador')),
          ...res.data
        ].sort((a, b) => new Date(b.creado_en) - new Date(a.creado_en));
        
        console.log('🔄 Merged borradores:', this.borradores.length);
      } finally {
        this.cargandoBorradores = false
      }
    },

    async cargarStories() {
      this.cargandoStories = true
      try {
        const [pub, bor, pro] = await Promise.all([
          api.get('/publicaciones/?tab=publicadas'),
          api.get('/publicaciones/?tab=borradores'),
          api.get('/publicaciones/?tab=programadas'),
        ])
        const isStory = (p) => p.tipo_publicacion === 'story' || p.formato === 'story'
        this.stories = [...pub.data, ...bor.data, ...pro.data]
          .filter(isStory)
          .sort((a, b) => new Date(b.creado_en || 0) - new Date(a.creado_en || 0))
      } finally {
        this.cargandoStories = false
      }
    },

    async cargarProgramadas() {
      this.cargandoProgramadas = true
      try {
        const res = await api.get('/publicaciones/?tab=programadas')
        this.programadas = res.data
      } finally {
        this.cargandoProgramadas = false
      }
    },

async generarPublicacion(productoId, plataforma, formato = 'post') {  // NEW: formato param default post
      this.generando = true
      try {
        const res = await api.post(`/publicaciones/generar/${productoId}?plataforma=${plataforma}&formato=${formato}`)  // NEW: + &formato=
        console.log('✅ Nueva publicación generada:', res.data.id);
        
        // Marcar como local_created para merge protection
        res.data.local_created = true;
        res.data.estado = 'borrador';
        
        this.borradores.unshift(res.data)
        console.log('➕ Agregado a borradores local:', this.borradores[0].id);
        return res.data
      } finally {
        this.generando = false
      }
    },

    async generarContenidoProducto(productoId, formatos) {
      this.generando = true
      try {
        const res = await api.post(`/productos/${productoId}/generar-contenido`, {
          formatos,
        })
        const publicaciones = Array.isArray(res.data) ? res.data : []
        publicaciones.forEach((pub) => {
          pub.local_created = true
          if (pub.estado === 'borrador') {
            this.borradores.unshift(pub)
          } else if (pub.estado === 'programada' || pub.estado === 'lista') {
            this.programadas.unshift(pub)
          } else {
            this.publicaciones.unshift(pub)
          }
        })
        return publicaciones
      } finally {
        this.generando = false
      }
    },

    async crearPublicacion(datos) {
      const res = await api.post('/publicaciones/', datos)
      const pub = res.data
      const isStory = pub.tipo_publicacion === 'story' || pub.formato === 'story'
      if (isStory) {
        this.stories.unshift(pub)
      } else if (pub.estado === 'borrador') {
        pub.local_created = true
        this.borradores.unshift(pub)
      } else {
        this.programadas.unshift(pub)
      }
      return pub
    },

    async crearDesdeContenido(contenidoAutomaticoId, plataforma, publicarEn = null, autoPublicar = false) {
      const res = await api.post('/publicaciones/desde-contenido', {
        contenido_automatico_id: contenidoAutomaticoId,
        plataforma,
        publicar_en: publicarEn,
        auto_publicar: autoPublicar,
      })
      const pubs = res.data
      pubs.forEach(pub => {
        if (pub.estado === 'publicado') {
          this.publicaciones.unshift(pub)
        } else if (pub.estado === 'programada' || pub.estado === 'lista') {
          this.programadas.unshift(pub)
        } else {
          this.borradores.unshift(pub)
        }
      })
      return pubs
    },

async publicarAhora(publicacionId) {
      const res = await api.post(`/publicaciones/${publicacionId}/publicar`)
      // Move from whichever list to publicaciones
      this.borradores  = this.borradores.filter(p => p.id !== publicacionId)
      this.programadas = this.programadas.filter(p => p.id !== publicacionId)
      if (res.data.publicacion) {
        this.publicaciones.unshift(res.data.publicacion)
      }
      return res.data
    },

    async cancelarProgramada(publicacionId) {
      await api.delete(`/publicaciones/${publicacionId}`)
      this.programadas = this.programadas.filter(p => p.id !== publicacionId)
    },

    async variarPublicacion(publicacionId) {
      const res = await api.post(`/publicaciones/${publicacionId}/variar`)
      this.borradores.unshift(res.data)
      return res.data
    },

    async regenerarTexto(publicacionId) {
      const res = await api.post(`/publicaciones/${publicacionId}/regenerar-texto`)
      this._actualizarEnListas(res.data)
      return res.data
    },

    async actualizarPublicacion(publicacionId, campos) {
      const res = await api.put(`/publicaciones/${publicacionId}`, campos)
      this._actualizarEnListas(res.data)
      return res.data
    },

    async eliminarPublicacion(publicacionId) {
      await api.delete(`/publicaciones/${publicacionId}`)
      this.publicaciones = this.publicaciones.filter(p => p.id !== publicacionId)
      this.borradores    = this.borradores.filter(p => p.id !== publicacionId)
      this.programadas   = this.programadas.filter(p => p.id !== publicacionId)
      this.stories       = this.stories.filter(p => p.id !== publicacionId)
    },

    // Internal helper: update record in whichever list contains it
    _actualizarEnListas(pub) {
      const upd = (list) => {
        const i = list.findIndex(p => p.id === pub.id)
        if (i !== -1) list[i] = pub
      }
      upd(this.publicaciones)
      upd(this.borradores)
      upd(this.programadas)
    },
  },
})
