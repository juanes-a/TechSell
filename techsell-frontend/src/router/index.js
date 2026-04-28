import { createRouter, createWebHistory } from 'vue-router'
import Landing from '../views/Landing.vue'
import Login from '../views/Login.vue'

// negocio
import NegocioDashboard from '../views/negocio/Dashboard.vue'
import Productos from '../views/negocio/Productos.vue'
import Mensajes from '../views/negocio/Mensajes.vue'

// configuracion
import ConfigNegocio      from '../views/configuracion/ConfigNegocio.vue'
import ConfigWhatsapp    from '../views/configuracion/ConfigWhatsapp.vue'
import ConfigMeta        from '../views/configuracion/ConfigMeta.vue'
import ConfigMarketplace from '../views/configuracion/ConfigMarketplace.vue'
import ConfigAgenteMensajes from '../views/configuracion/ConfigAgenteMensajes.vue'

// superadmin
import SuperDashboard from '../views/superadmin/Dashboard.vue'
import Negocios from '../views/superadmin/Negocios.vue'

const routes = [
  { path: '/',     component: Landing, meta: { public: true } },
  { path: '/login', component: Login,  meta: { public: true } },

  // negocio
  { path: '/negocio/dashboard',    component: NegocioDashboard, meta: { rol: 'negocio' } },
  { path: '/negocio/productos',    component: Productos,        meta: { rol: 'negocio' } },
  { path: '/negocio/Publicaciones', redirect: '/negocio/posts' },
  { path: '/negocio/publicaciones', redirect: '/negocio/posts' },
  { path: '/negocio/posts',        component: () => import('../views/negocio/Posts.vue'),            meta: { rol: 'negocio' } },
  { path: '/negocio/reels',        component: () => import('../views/negocio/Reels.vue'),            meta: { rol: 'negocio' } },
  { path: '/negocio/stories',      component: () => import('../views/negocio/Stories.vue'),          meta: { rol: 'negocio' } },
  { path: '/negocio/mensajes',     component: Mensajes,                                              meta: { rol: 'negocio' } },
  { path: '/negocio/marketplace',  component: () => import('../views/negocio/MarketplaceView.vue'),  meta: { rol: 'negocio' } },

  // configuracion
  { path: '/negocio/configuracion',         redirect: '/configuracion/negocio' },
  { path: '/configuracion/negocio',         component: ConfigNegocio,    meta: { rol: 'negocio' } },
  { path: '/configuracion/whatsapp',        component: ConfigWhatsapp,   meta: { rol: 'negocio' } },
  { path: '/configuracion/meta',            component: ConfigMeta,            meta: { rol: 'negocio' } },
  { path: '/configuracion/marketplace',     component: ConfigMarketplace,     meta: { rol: 'negocio' } },
  { path: '/configuracion/agente-mensajes', component: ConfigAgenteMensajes,  meta: { rol: 'negocio' } },

  // superadmin
  { path: '/superadmin/dashboard', component: SuperDashboard, meta: { rol: 'superadmin' } },
  { path: '/superadmin/negocios',  component: Negocios,       meta: { rol: 'superadmin' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

function homeForRol(rol) {
  return rol === 'superadmin' ? '/superadmin/dashboard' : '/negocio/dashboard'
}

router.beforeEach((to, _from, next) => {
  // access_token → sessionStorage | refresh_token y rol → localStorage
  const token = sessionStorage.getItem('token') || localStorage.getItem('refresh_token')
  const rol   = localStorage.getItem('rol')

  // Rutas públicas
  if (to.meta.public) {
    return token ? next(homeForRol(rol)) : next()
  }

  // Sin token → login
  if (!token) return next('/login')

  // Ruta protegida por rol específico
  if (to.meta.rol && to.meta.rol !== rol) {
    return next(homeForRol(rol))
  }

  next()
})

export default router
