<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useNotificacionesStore } from './stores/notificaciones'
import { useAuthStore } from './stores/auth'

const route      = useRoute()
const router     = useRouter()
const notifStore = useNotificacionesStore()
const auth       = useAuthStore()

const PUBLIC_PATHS = ['/', '/login']
const showSidebar  = () => !PUBLIC_PATHS.includes(route.path)

// ── Collapsible sidebar ──────────────────────────────────────────────
const collapsed = ref(localStorage.getItem('sb-collapsed') === 'true')
function toggleSidebar() {
  collapsed.value = !collapsed.value
  localStorage.setItem('sb-collapsed', collapsed.value)
  // Cierra sub-menús al colapsar para evitar layout extraño
  if (collapsed.value) {
    configOpen.value    = false
    contenidoOpen.value = false
  }
}

// ── Sub-menús ────────────────────────────────────────────────────────
const configOpen    = ref(route.path.startsWith('/configuracion'))
const contenidoOpen = ref(['/negocio/posts', '/negocio/reels', '/negocio/stories'].some(p => route.path.startsWith(p)))

watch(() => route.path, (p) => {
  if (p.startsWith('/configuracion')) configOpen.value = true
  if (['/negocio/posts', '/negocio/reels', '/negocio/stories'].some(x => p.startsWith(x))) contenidoOpen.value = true
  if (auth.rol === 'negocio' && !notifStore.conectado) notifStore.conectar()
})

watch(() => auth.rol, (r) => {
  if (r === 'negocio') notifStore.conectar()
  else notifStore.desconectar()
}, { immediate: true })

function logout() {
  notifStore.desconectar()
  auth.clearAuth()
  router.push('/login')
}

function irAConversacion(notif) {
  notifStore.cerrar(notif.id)
  router.push('/negocio/mensajes')
}

// ── SVG icon paths ───────────────────────────────────────────────────
const icons = {
  dashboard:   'M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6',
  products:    'M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4',
  content:     'M11 5.882V19.24a1.76 1.76 0 01-3.417.592l-2.147-6.15M18 13a3 3 0 100-6M5.436 13.683A4.001 4.001 0 017 6h1.832c4.1 0 7.625-1.234 9.168-3v14c-1.543-1.766-5.067-3-9.168-3H7a3.988 3.988 0 01-1.564-.317z',
  messages:    'M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z',
  marketplace: 'M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z',
  settings:    'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z M15 12a3 3 0 11-6 0 3 3 0 016 0z',
  posts:       'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z',
  reels:       'M15 10l4.553-2.069A1 1 0 0121 8.82v6.36a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z',
  stories:     'M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z',
  channels:    'M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.141 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0',
  info:        'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
  whatsapp:    'M8 12h.01M12 12h.01M16 12h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z',
  meta:        'M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1',
  negocios:    'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
  chevron:     'M9 5l7 7-7 7',
  chevronsLeft:'M11 19l-7-7 7-7m8 14l-7-7 7-7',
  logout:      'M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1',
  bell:        'M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9',
}
</script>

<template>
  <!-- Rutas públicas -->
  <router-view v-if="!showSidebar()" />

  <!-- Rutas protegidas -->
  <div v-else class="app-shell">

    <!-- ══ TOGGLE BUTTON ═══════════════════════════════════════════════ -->
    <button
      class="sb-toggle"
      :class="{ 'sb-toggle--collapsed': collapsed }"
      @click="toggleSidebar"
      :title="collapsed ? 'Expandir sidebar' : 'Minimizar sidebar'"
    >
      <svg
        class="sb-toggle-icon"
        :class="{ 'sb-toggle-icon--collapsed': collapsed }"
        fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"
      >
        <path stroke-linecap="round" stroke-linejoin="round" :d="icons.chevronsLeft"/>
      </svg>
    </button>

    <!-- ══ SIDEBAR ══════════════════════════════════════════════════════ -->
    <aside class="sidebar" :class="{ 'sidebar--collapsed': collapsed }">

      <!-- Logo -->
      <div class="sb-logo" :class="{ 'sb-logo--collapsed': collapsed }">
        <div class="logo-icon">
          <svg viewBox="0 0 24 24" fill="none" class="w-5 h-5 text-white" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
        </div>
        <div class="logo-text-block">
          <div class="logo-text">Tech<span class="text-purple-400">Sell</span></div>
          <div class="logo-sub">{{ auth.rol === 'superadmin' ? 'Super Admin' : 'Panel de ventas' }}</div>
        </div>
      </div>

      <div class="sb-divider" />

      <!-- Nav superadmin -->
      <nav v-if="auth.rol === 'superadmin'" class="sb-nav">
        <router-link
          to="/superadmin/dashboard"
          class="nav-link"
          :data-tip="collapsed ? 'Dashboard' : null"
        >
          <span class="nav-icon-wrap">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.dashboard"/>
            </svg>
          </span>
          <span class="nav-label">Dashboard</span>
        </router-link>

        <router-link
          to="/superadmin/negocios"
          class="nav-link"
          :data-tip="collapsed ? 'Negocios' : null"
        >
          <span class="nav-icon-wrap">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.negocios"/>
            </svg>
          </span>
          <span class="nav-label">Negocios</span>
        </router-link>
      </nav>

      <!-- Nav negocio -->
      <nav v-else class="sb-nav">

        <router-link
          to="/negocio/dashboard"
          class="nav-link"
          :data-tip="collapsed ? 'Dashboard' : null"
        >
          <span class="nav-icon-wrap">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.dashboard"/>
            </svg>
          </span>
          <span class="nav-label">Dashboard</span>
        </router-link>

        <router-link
          to="/negocio/productos"
          class="nav-link"
          :data-tip="collapsed ? 'Productos' : null"
        >
          <span class="nav-icon-wrap">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.products"/>
            </svg>
          </span>
          <span class="nav-label">Productos</span>
        </router-link>

        <!-- Contenido collapsible -->
        <div class="nav-group">
          <button
            @click="!collapsed && (contenidoOpen = !contenidoOpen)"
            class="nav-link nav-link-btn"
            :class="{ 'nav-link-open': contenidoOpen && !collapsed }"
            :data-tip="collapsed ? 'Contenido' : null"
          >
            <span class="nav-icon-wrap">
              <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
                <path stroke-linecap="round" stroke-linejoin="round" :d="icons.content"/>
              </svg>
            </span>
            <span class="nav-label flex-1 text-left">Contenido</span>
            <svg
              v-if="!collapsed"
              class="chevron"
              :class="{ 'chevron-open': contenidoOpen }"
              fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"
            >
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.chevron"/>
            </svg>
          </button>
          <Transition name="collapse">
            <div v-if="contenidoOpen && !collapsed" class="nav-sub">
              <router-link to="/negocio/posts"   class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.posts"/></svg>
                Posts
              </router-link>
              <router-link to="/negocio/reels"   class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.reels"/></svg>
                Reels
              </router-link>
              <router-link to="/negocio/stories" class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.stories"/></svg>
                Stories
              </router-link>
            </div>
          </Transition>
        </div>

        <router-link
          to="/negocio/mensajes"
          class="nav-link"
          :data-tip="collapsed ? 'Mensajes' : null"
        >
          <span class="nav-icon-wrap" style="position:relative">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.messages"/>
            </svg>
            <!-- Badge en icono cuando está colapsado -->
            <span
              v-if="notifStore.notificaciones.length && collapsed"
              class="icon-badge"
            >{{ notifStore.notificaciones.length }}</span>
          </span>
          <span class="nav-label">Mensajes</span>
          <!-- Badge en texto cuando está expandido -->
          <span v-if="notifStore.notificaciones.length && !collapsed" class="notif-badge">
            {{ notifStore.notificaciones.length }}
          </span>
        </router-link>

        <router-link
          to="/negocio/marketplace"
          class="nav-link"
          :data-tip="collapsed ? 'Marketplace' : null"
        >
          <span class="nav-icon-wrap">
            <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.marketplace"/>
            </svg>
          </span>
          <span class="nav-label">Marketplace</span>
        </router-link>

        <!-- Configuración collapsible -->
        <div class="nav-group">
          <button
            @click="!collapsed && (configOpen = !configOpen)"
            class="nav-link nav-link-btn"
            :class="{ 'nav-link-open': configOpen && !collapsed }"
            :data-tip="collapsed ? 'Configuración' : null"
          >
            <span class="nav-icon-wrap">
              <svg class="nav-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8">
                <path stroke-linecap="round" stroke-linejoin="round" :d="icons.settings"/>
              </svg>
            </span>
            <span class="nav-label flex-1 text-left">Configuración</span>
            <svg
              v-if="!collapsed"
              class="chevron"
              :class="{ 'chevron-open': configOpen }"
              fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"
            >
              <path stroke-linecap="round" stroke-linejoin="round" :d="icons.chevron"/>
            </svg>
          </button>
          <Transition name="collapse">
            <div v-if="configOpen && !collapsed" class="nav-sub">
              <router-link to="/configuracion/negocio"     class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.info"/></svg>
                Negocio
              </router-link>
              <router-link to="/configuracion/whatsapp"    class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.whatsapp"/></svg>
                WhatsApp
              </router-link>
              <router-link to="/configuracion/meta"        class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.meta"/></svg>
                Facebook & IG
              </router-link>
              <router-link to="/configuracion/marketplace" class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" :d="icons.marketplace"/></svg>
                Marketplace
              </router-link>
              <router-link to="/configuracion/agente-mensajes" class="nav-sub-link">
                <svg class="w-3.5 h-3.5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8"><path stroke-linecap="round" stroke-linejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714a2.25 2.25 0 001.357 2.059l.096.04A19.53 19.53 0 0118 13.5m-9 1L7.5 18M18 13.5l-1.5 4.5M7.5 18h9"/></svg>
                Agente de Mensajes
              </router-link>
            </div>
          </Transition>
        </div>

      </nav>

      <div class="flex-1" />

      <!-- Footer user + logout -->
      <div class="sb-footer" :class="{ 'sb-footer--collapsed': collapsed }">
        <div class="user-card" :class="{ 'user-card--collapsed': collapsed }">
          <div class="user-avatar">{{ auth.inicial }}</div>
          <div class="user-info">
            <div class="user-name">{{ auth.user.nombre ?? 'Usuario' }}</div>
            <div class="user-role">{{ auth.rol }}</div>
          </div>
        </div>
        <button
          @click="logout"
          class="logout-btn"
          :class="{ 'logout-btn--collapsed': collapsed }"
          :title="collapsed ? 'Cerrar sesión' : undefined"
        >
          <svg class="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" :d="icons.logout"/>
          </svg>
          <span class="nav-label">Cerrar sesión</span>
        </button>
      </div>
    </aside>

    <!-- ══ MAIN ══════════════════════════════════════════════════════ -->
    <main
      class="sb-main"
      :style="{ marginLeft: collapsed ? '64px' : '230px' }"
    >
      <router-view />
    </main>

    <!-- ══ TOASTS ═════════════════════════════════════════════════════ -->
    <div class="toast-stack" v-if="auth.rol === 'negocio'">
      <TransitionGroup name="toast" tag="div" style="display:flex;flex-direction:column;gap:0.75rem">
        <div v-for="notif in notifStore.notificaciones" :key="notif.id" class="toast-card">
          <div class="toast-header">
            <div class="toast-bell">
              <svg class="w-4 h-4 text-purple-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" :d="icons.bell"/>
              </svg>
            </div>
            <p class="toast-mensaje">{{ notif.mensaje }}</p>
            <button @click="notifStore.cerrar(notif.id)" class="toast-close">✕</button>
          </div>
          <div v-if="notif.cliente || notif.producto" class="toast-meta">
            <span v-if="notif.cliente">👤 {{ notif.cliente }}</span>
            <span v-if="notif.cliente && notif.producto"> · </span>
            <span v-if="notif.producto">📦 {{ notif.producto }}</span>
          </div>
          <button @click="irAConversacion(notif)" class="toast-btn-ver">Ver conversación →</button>
          <div class="toast-progress"></div>
        </div>
      </TransitionGroup>
    </div>

  </div>
</template>

<style>
/* ═══════════════════════════════════════════════════════════════════
   APP SHELL
═══════════════════════════════════════════════════════════════════ */
.app-shell {
  min-height: 100vh;
  background: #0a0f1e;
  display: flex;
}

/* ═══════════════════════════════════════════════════════════════════
   TOGGLE BUTTON
═══════════════════════════════════════════════════════════════════ */
.sb-toggle {
  position: fixed;
  /* Sits right on the sidebar edge */
  left: calc(230px - 14px);
  top: 22px;
  z-index: 200;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #1e293b;
  border: 1px solid rgba(168, 85, 247, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 0 0 4px #0a0f1e, 0 2px 8px rgba(0,0,0,0.5);
  transition: left 0.3s cubic-bezier(0.4, 0, 0.2, 1), background 0.15s ease, box-shadow 0.15s ease;
}
.sb-toggle--collapsed {
  left: calc(64px - 14px);
}
.sb-toggle:hover {
  background: #2d3748;
  box-shadow: 0 0 0 4px #0a0f1e, 0 0 12px rgba(168, 85, 247, 0.4);
}
.sb-toggle-icon {
  width: 13px;
  height: 13px;
  color: #a855f7;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.sb-toggle-icon--collapsed {
  transform: rotate(180deg);
}

/* ═══════════════════════════════════════════════════════════════════
   SIDEBAR
═══════════════════════════════════════════════════════════════════ */
.sidebar {
  width: 230px;
  min-width: 230px;
  position: fixed;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: linear-gradient(180deg, #0d1426 0%, #0a0f1e 100%);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
  z-index: 100;
  overflow: hidden;
  /* The key: smooth width transition */
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1),
              min-width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.sidebar--collapsed {
  width: 64px;
  min-width: 64px;
}

/* scrollbar */
.sidebar::-webkit-scrollbar { width: 3px; }
.sidebar::-webkit-scrollbar-track { background: transparent; }
.sidebar::-webkit-scrollbar-thumb { background: rgba(168,85,247,0.3); border-radius: 2px; }

/* ── Logo ── */
.sb-logo {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 14px 18px;
  min-width: 230px; /* prevent wrapping during animation */
  transition: padding 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.sb-logo--collapsed {
  padding: 20px 0 18px;
  justify-content: center;
  min-width: 64px;
}
.logo-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, #7c3aed, #a855f7);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 0 16px rgba(168,85,247,0.4);
  transition: box-shadow 0.3s ease;
}
.sidebar--collapsed .logo-icon {
  box-shadow: 0 0 20px rgba(168,85,247,0.5);
}
.logo-text-block {
  overflow: hidden;
}
.logo-text {
  font-size: 18px;
  font-weight: 800;
  color: white;
  letter-spacing: -0.3px;
  white-space: nowrap;
}
.logo-sub {
  font-size: 10px;
  color: #4b5563;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin-top: 1px;
  white-space: nowrap;
}

.sb-divider {
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.06), transparent);
  margin: 0 14px 10px;
  flex-shrink: 0;
  transition: margin 0.3s ease;
}
.sidebar--collapsed .sb-divider {
  margin: 0 10px 10px;
}

/* ── Nav ── */
.sb-nav {
  padding: 0 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow: hidden;
}

/* ── Nav link ── */
.nav-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 8px;
  border-radius: 10px;
  color: #6b7280;
  font-size: 13.5px;
  font-weight: 500;
  text-decoration: none;
  transition: color 0.18s ease, background 0.18s ease, border-color 0.18s ease, padding 0.3s cubic-bezier(0.4, 0, 0.2, 1), justify-content 0.3s ease;
  cursor: pointer;
  border: 1px solid transparent;
  position: relative;
  white-space: nowrap;
}
.sidebar--collapsed .nav-link {
  justify-content: center;
  padding: 9px;
  gap: 0;
}
.nav-link:hover {
  color: #e2e8f0;
  background: rgba(255,255,255,0.05);
  border-color: rgba(255,255,255,0.06);
}
.nav-link.router-link-active {
  color: #c084fc;
  background: rgba(168,85,247,0.12);
  border-color: rgba(168,85,247,0.2);
}
.nav-link.router-link-active .nav-icon-wrap {
  background: rgba(168,85,247,0.2);
  color: #a855f7;
}
.nav-link.nav-link-open {
  color: #c084fc;
  background: rgba(168,85,247,0.08);
  border-color: rgba(168,85,247,0.15);
}
.nav-link-btn {
  width: 100%;
  background: none;
  border: 1px solid transparent;
}

/* ── Nav labels (fade out when collapsed) ── */
.nav-label {
  transition: opacity 0.2s ease, max-width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
  max-width: 160px;
  opacity: 1;
  white-space: nowrap;
}
.sidebar--collapsed .nav-label {
  opacity: 0;
  max-width: 0;
  pointer-events: none;
}

/* ── Icon wrapper ── */
.nav-icon-wrap {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: rgba(255,255,255,0.04);
  transition: background 0.18s ease, transform 0.18s ease;
}
.nav-link:hover .nav-icon-wrap {
  background: rgba(255,255,255,0.08);
  transform: scale(1.05);
}
.nav-icon {
  width: 15px;
  height: 15px;
}

/* ── Chevron ── */
.chevron {
  width: 12px;
  height: 12px;
  color: #4b5563;
  transition: transform 0.22s ease, opacity 0.2s ease;
  flex-shrink: 0;
}
.chevron-open { transform: rotate(90deg); }

/* ── Sub nav ── */
.nav-group { display: flex; flex-direction: column; }
.nav-sub {
  display: flex;
  flex-direction: column;
  gap: 1px;
  margin: 2px 0 2px 36px;
  padding-left: 10px;
  border-left: 1px solid rgba(168,85,247,0.2);
}
.nav-sub-link {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 7px 8px;
  border-radius: 7px;
  color: #6b7280;
  font-size: 12.5px;
  font-weight: 500;
  text-decoration: none;
  transition: all 0.15s ease;
  white-space: nowrap;
}
.nav-sub-link:hover {
  color: #d1d5db;
  background: rgba(255,255,255,0.04);
}
.nav-sub-link.router-link-active {
  color: #c084fc;
  background: rgba(168,85,247,0.1);
}

/* Collapse animation (for sub-menus) */
.collapse-enter-active,
.collapse-leave-active {
  transition: opacity 0.22s ease, max-height 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}
.collapse-enter-from,
.collapse-leave-to  { opacity: 0; max-height: 0; }
.collapse-enter-to,
.collapse-leave-from { opacity: 1; max-height: 200px; }

/* ── Notification badges ── */
.notif-badge {
  margin-left: auto;
  background: #7c3aed;
  color: white;
  font-size: 10px;
  font-weight: 700;
  min-width: 18px;
  height: 18px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 4px;
  animation: pulse-badge 2s infinite;
}
.icon-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  background: #7c3aed;
  color: white;
  font-size: 9px;
  font-weight: 700;
  min-width: 15px;
  height: 15px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 3px;
  border: 1.5px solid #0a0f1e;
  animation: pulse-badge 2s infinite;
}
@keyframes pulse-badge {
  0%, 100% { box-shadow: 0 0 8px rgba(124,58,237,0.6); }
  50%       { box-shadow: 0 0 16px rgba(124,58,237,0.9); }
}

/* ── Tooltips when collapsed (pure CSS) ── */
[data-tip] { position: relative; }
[data-tip]:hover::after {
  content: attr(data-tip);
  position: absolute;
  left: calc(100% + 14px);
  top: 50%;
  transform: translateY(-50%);
  background: #1e293b;
  color: #e2e8f0;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
  border: 1px solid rgba(168,85,247,0.3);
  box-shadow: 0 4px 16px rgba(0,0,0,0.4);
  pointer-events: none;
  z-index: 300;
  animation: tooltip-in 0.15s ease forwards;
}
[data-tip]:hover::before {
  content: '';
  position: absolute;
  left: calc(100% + 8px);
  top: 50%;
  transform: translateY(-50%);
  border: 5px solid transparent;
  border-right-color: rgba(168,85,247,0.3);
  pointer-events: none;
  z-index: 300;
}
@keyframes tooltip-in {
  from { opacity: 0; transform: translateY(-50%) translateX(-4px); }
  to   { opacity: 1; transform: translateY(-50%) translateX(0); }
}

/* ── Footer ── */
.sb-footer {
  padding: 12px 8px 16px;
  border-top: 1px solid rgba(255,255,255,0.05);
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex-shrink: 0;
  transition: padding 0.3s ease;
}
.sb-footer--collapsed {
  padding: 12px 8px 16px;
  align-items: center;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.06);
  border-radius: 10px;
  padding: 10px;
  overflow: hidden;
  transition: padding 0.3s ease, border-radius 0.3s ease;
}
.user-card--collapsed {
  padding: 6px;
  border-radius: 8px;
  background: transparent;
  border-color: transparent;
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #7c3aed, #ec4899);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-weight: 700;
  font-size: 13px;
  flex-shrink: 0;
}
.user-info { min-width: 0; overflow: hidden; }
.user-name {
  color: #e2e8f0;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.user-role {
  color: #4b5563;
  font-size: 11px;
  text-transform: capitalize;
}

.logout-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 7px;
  border-radius: 8px;
  color: #4b5563;
  font-size: 12px;
  font-weight: 500;
  background: none;
  border: none;
  cursor: pointer;
  transition: color 0.15s ease, background 0.15s ease;
  white-space: nowrap;
  overflow: hidden;
}
.logout-btn:hover {
  color: #ef4444;
  background: rgba(239,68,68,0.08);
}
.logout-btn--collapsed {
  padding: 7px;
  width: auto;
}

/* ═══════════════════════════════════════════════════════════════════
   MAIN CONTENT
═══════════════════════════════════════════════════════════════════ */
.sb-main {
  flex: 1;
  padding: 2rem;
  min-height: 100vh;
  /* Smooth margin transition matches sidebar width transition */
  transition: margin-left 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

/* ═══════════════════════════════════════════════════════════════════
   TOASTS
═══════════════════════════════════════════════════════════════════ */
.toast-stack {
  position: fixed;
  top: 1.25rem;
  right: 1.25rem;
  z-index: 9999;
  width: 340px;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  pointer-events: none;
}
.toast-card {
  background: rgba(13,20,38,0.95);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(168,85,247,0.35);
  border-radius: 14px;
  padding: 1rem;
  box-shadow: 0 8px 32px rgba(0,0,0,0.5), 0 0 0 1px rgba(168,85,247,0.08);
  pointer-events: all;
  position: relative;
  overflow: hidden;
}
.toast-bell {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: rgba(168,85,247,0.12);
  border: 1px solid rgba(168,85,247,0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.toast-header {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
}
.toast-mensaje {
  flex: 1;
  color: white;
  font-size: 0.85rem;
  font-weight: 600;
  line-height: 1.4;
}
.toast-close {
  color: #64748b;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 0.85rem;
  padding: 0;
  flex-shrink: 0;
  transition: color .15s;
}
.toast-close:hover { color: white; }
.toast-meta {
  color: #94a3b8;
  font-size: 0.76rem;
  margin-top: 0.4rem;
  margin-left: 2.1rem;
}
.toast-btn-ver {
  display: block;
  margin-top: 0.75rem;
  margin-left: 2.1rem;
  background: rgba(168,85,247,0.12);
  color: #c084fc;
  border: 1px solid rgba(168,85,247,0.25);
  border-radius: 7px;
  padding: 0.35rem 0.85rem;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: background .15s;
}
.toast-btn-ver:hover { background: rgba(168,85,247,0.24); }
.toast-progress {
  position: absolute;
  bottom: 0;
  left: 0;
  height: 2px;
  width: 100%;
  background: linear-gradient(90deg, #a855f7, #7c3aed);
  transform-origin: left;
  animation: progress-shrink 8s linear forwards;
}

.toast-enter-active { transition: all 0.3s cubic-bezier(0.34,1.56,0.64,1); }
.toast-leave-active { transition: all 0.22s ease; }
.toast-enter-from   { opacity: 0; transform: translateX(100%) scale(0.9); }
.toast-leave-to     { opacity: 0; transform: translateX(60%) scale(0.95); }

@keyframes progress-shrink {
  from { transform: scaleX(1); }
  to   { transform: scaleX(0); }
}
</style>
