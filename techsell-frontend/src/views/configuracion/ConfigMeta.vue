<template>
  <div class="max-w-2xl mx-auto pb-24 px-6 sm:px-8 select-none bg-[#0a0a0f] min-h-screen font-sans">

    <header class="mb-10 pt-12 border-b border-[#2a2a3a]/50 pb-8">
      <div class="flex items-center gap-3 mb-3">
        <div class="p-2.5 bg-blue-500/10 border border-blue-500/20 rounded-xl">
          <svg xmlns="http://www.w3.org/2000/svg" class="w-6 h-6 text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>
          </svg>
        </div>
        <h1 class="text-3xl font-extrabold text-white tracking-tight">Facebook & Instagram</h1>
      </div>
      <p class="text-slate-400 text-sm max-w-xl leading-relaxed">
        Configura las credenciales globales de Meta para que el bot responda mensajes de Facebook Messenger e Instagram Direct.
      </p>
    </header>

    <!-- Badges de estado -->
    <div class="flex gap-3 mb-8">
      <span :class="fbConectado
        ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-400'
        : 'bg-slate-700/30 border-slate-600/30 text-slate-500'"
        class="flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-semibold">
        <span class="w-1.5 h-1.5 rounded-full" :class="fbConectado ? 'bg-emerald-400' : 'bg-slate-500'"></span>
        Facebook {{ fbConectado ? 'conectado' : 'no configurado' }}
      </span>
      <span :class="igConectado
        ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-400'
        : 'bg-slate-700/30 border-slate-600/30 text-slate-500'"
        class="flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs font-semibold">
        <span class="w-1.5 h-1.5 rounded-full" :class="igConectado ? 'bg-emerald-400' : 'bg-slate-500'"></span>
        Instagram {{ igConectado ? 'conectado' : 'no configurado' }}
      </span>
    </div>

    <!-- Formulario -->
    <div class="bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden">
      <div class="px-8 py-5 border-b border-[#2a2a3a]/50 bg-gradient-to-r from-[#1a1a24] to-transparent">
        <h2 class="text-sm font-semibold text-slate-100">Credenciales de la API de Meta</h2>
        <p class="text-xs text-slate-500 mt-0.5">Obtén estos datos desde el Panel de Desarrolladores de Meta</p>
      </div>

      <div class="p-8 space-y-6">

        <!-- Token de acceso de página -->
        <div>
          <label class="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Token de acceso de página (Facebook)
          </label>
          <div class="flex gap-2">
            <input
              v-model="form.page_access_token"
              :type="show.pageToken ? 'text' : 'password'"
              class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 font-mono"
              placeholder="EAA..."
              autocomplete="off"
            />
            <button @click="show.pageToken = !show.pageToken" class="btn-toggle-vis">
              {{ show.pageToken ? '🙈' : '👁' }}
            </button>
          </div>
        </div>

        <!-- App Secret -->
        <div>
          <label class="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
            Clave secreta de la app (App Secret)
          </label>
          <div class="flex gap-2">
            <input
              v-model="form.app_secret"
              :type="show.appSecret ? 'text' : 'password'"
              class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 font-mono"
              placeholder="Tu App Secret"
              autocomplete="off"
            />
            <button @click="show.appSecret = !show.appSecret" class="btn-toggle-vis">
              {{ show.appSecret ? '🙈' : '👁' }}
            </button>
          </div>
        </div>

        <div class="border-t border-[#2a2a3a]/50 pt-6">
          <div class="flex items-center gap-2 mb-4">
            <span class="text-base">📷</span>
            <span class="text-xs font-semibold text-slate-400 uppercase tracking-wider">Instagram</span>
          </div>

          <!-- IG User ID -->
          <div class="mb-5">
            <label class="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
              ID de usuario de Instagram
            </label>
            <input
              v-model="form.ig_user_id"
              type="text"
              class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 font-mono"
              placeholder="Ej: 17841443439481109"
            />
          </div>

          <!-- IG Access Token -->
          <div>
            <label class="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
              Token de acceso de Instagram
            </label>
            <div class="flex gap-2">
              <input
                v-model="form.ig_access_token"
                :type="show.igToken ? 'text' : 'password'"
                class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 font-mono"
                placeholder="EAA... o IGAAT..."
                autocomplete="off"
              />
              <button @click="show.igToken = !show.igToken" class="btn-toggle-vis">
                {{ show.igToken ? '🙈' : '👁' }}
              </button>
            </div>
          </div>
        </div>

        <!-- Mensajes de feedback -->
        <div v-if="msg" :class="msg.startsWith('✅') ? 'msg-ok' : 'msg-err'">{{ msg }}</div>

        <div v-if="fbTestResult" :class="fbTestResult.ok ? 'msg-ok' : 'msg-err'">
          <template v-if="fbTestResult.ok">✅ Facebook conectado a: <strong>{{ fbTestResult.nombre_pagina }}</strong></template>
          <template v-else>❌ Token de Facebook inválido o sin permisos</template>
        </div>

        <div v-if="igTestResult" :class="igTestResult.ok ? 'msg-ok' : 'msg-err'">
          <template v-if="igTestResult.ok">✅ Instagram conectado a: <strong>@{{ igTestResult.username }}</strong></template>
          <template v-else>❌ Token de Instagram inválido o sin permisos</template>
        </div>

        <!-- Botones -->
        <div class="flex flex-wrap items-center gap-3 pt-2 border-t border-[#2a2a3a]/50">
          <button @click="guardar" :disabled="guardando"
            class="px-5 py-2.5 rounded-xl text-sm font-semibold text-white bg-purple-600 hover:bg-purple-500 transition-colors disabled:opacity-50 disabled:cursor-not-allowed">
            {{ guardando ? 'Guardando...' : 'Guardar' }}
          </button>
          <button @click="probarFacebook" :disabled="fbTestando"
            class="px-5 py-2.5 rounded-xl text-sm font-semibold text-purple-400 bg-transparent border border-purple-500/35 hover:bg-purple-500/10 transition-colors disabled:opacity-40 disabled:cursor-not-allowed">
            {{ fbTestando ? 'Probando...' : 'Probar Facebook' }}
          </button>
          <button @click="probarInstagram" :disabled="igTestando"
            class="px-5 py-2.5 rounded-xl text-sm font-semibold text-pink-400 bg-transparent border border-pink-500/35 hover:bg-pink-500/10 transition-colors disabled:opacity-40 disabled:cursor-not-allowed">
            {{ igTestando ? 'Probando...' : 'Probar Instagram' }}
          </button>
          <button @click="confirmarReveal" class="px-5 py-2.5 rounded-xl text-sm font-semibold text-orange-400 bg-transparent border border-orange-500/35 hover:bg-orange-500/10 transition-colors">
            👁 Ver mis tokens
          </button>
        </div>

      </div>
    </div>

    <!-- Modal Reveal Tokens -->
    <div v-if="mostrarTokens" class="fixed inset-0 z-50 flex items-center justify-center p-6 bg-black/70 backdrop-blur-sm" @click.self="ocultarTokens">
      <div class="bg-[#13131a]/95 border border-[#2a2a3a]/80 backdrop-blur-md rounded-3xl p-8 w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto shadow-2xl">
        <div class="flex items-center justify-between mb-6">
          <h3 class="text-xl font-bold text-white">🔑 Tus tokens reales</h3>
          <button @click="ocultarTokens" class="p-1.5 bg-slate-800/50 hover:bg-slate-700 rounded-xl text-slate-400 hover:text-white transition-all">
            ✕
          </button>
        </div>
        
        <div class="text-orange-400 text-sm mb-6 font-medium leading-relaxed">
          ⚠️ Guarda estos tokens en un lugar seguro. Son datos sensibles.
        </div>
        
        <div class="space-y-4 mb-8">
          <div v-if="tokensReal.page_access_token" class="flex gap-2">
            <input v-model="tokensReal.page_access_token" readonly class="flex-1 bg-[#0a0a0f]/80 border border-[#2a2a3a]/60 rounded-xl px-4 py-2.5 text-sm font-mono text-white focus:outline-none focus:border-orange-400/50 focus:ring-1 focus:ring-orange-400/30" />
            <button @click="copiarToken('page_access_token')" :class="copiadoCampo === 'page_access_token' ? 'copy-btn copied' : 'copy-btn'" class="px-4 py-2.5 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-xs font-semibold hover:bg-green-500/20 transition-all flex items-center gap-1 min-w-[80px]">
              {{ copiadoCampo === 'page_access_token' ? '✅ Copiado!' : '📋 Copiar' }}
            </button>
          </div>

          <div v-if="tokensReal.app_secret" class="flex gap-2">
            <input v-model="tokensReal.app_secret" readonly class="flex-1 bg-[#0a0a0f]/80 border border-[#2a2a3a]/60 rounded-xl px-4 py-2.5 text-sm font-mono text-white focus:outline-none focus:border-orange-400/50 focus:ring-1 focus:ring-orange-400/30" />
            <button @click="copiarToken('app_secret')" :class="copiadoCampo === 'app_secret' ? 'copy-btn copied' : 'copy-btn'" class="px-4 py-2.5 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-xs font-semibold hover:bg-green-500/20 transition-all flex items-center gap-1 min-w-[80px]">
              {{ copiadoCampo === 'app_secret' ? '✅ Copiado!' : '📋 Copiar' }}
            </button>
          </div>

          <div v-if="tokensReal.ig_access_token" class="flex gap-2">
            <input v-model="tokensReal.ig_access_token" readonly class="flex-1 bg-[#0a0a0f]/80 border border-[#2a2a3a]/60 rounded-xl px-4 py-2.5 text-sm font-mono text-white focus:outline-none focus:border-orange-400/50 focus:ring-1 focus:ring-orange-400/30" />
            <button @click="copiarToken('ig_access_token')" :class="copiadoCampo === 'ig_access_token' ? 'copy-btn copied' : 'copy-btn'" class="px-4 py-2.5 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-xs font-semibold hover:bg-green-500/20 transition-all flex items-center gap-1 min-w-[80px]">
              {{ copiadoCampo === 'ig_access_token' ? '✅ Copiado!' : '📋 Copiar' }}
            </button>
          </div>

          <div v-if="tokensReal.ig_user_id" class="flex gap-2">
            <input v-model="tokensReal.ig_user_id" readonly class="flex-1 bg-[#0a0a0f]/80 border border-[#2a2a3a]/60 rounded-xl px-4 py-2.5 text-sm font-mono text-white focus:outline-none focus:border-orange-400/50 focus:ring-1 focus:ring-orange-400/30" />
            <button @click="copiarToken('ig_user_id')" :class="copiadoCampo === 'ig_user_id' ? 'copy-btn copied' : 'copy-btn'" class="px-4 py-2.5 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-xs font-semibold hover:bg-green-500/20 transition-all flex items-center gap-1 min-w-[80px]">
              {{ copiadoCampo === 'ig_user_id' ? '✅ Copiado!' : '📋 Copiar' }}
            </button>
          </div>

          <div v-if="tokensReal.page_id" class="flex gap-2">
            <input v-model="tokensReal.page_id" readonly class="flex-1 bg-[#0a0a0f]/80 border border-[#2a2a3a]/60 rounded-xl px-4 py-2.5 text-sm font-mono text-white focus:outline-none focus:border-orange-400/50 focus:ring-1 focus:ring-orange-400/30" />
            <button @click="copiarToken('page_id')" :class="copiadoCampo === 'page_id' ? 'copy-btn copied' : 'copy-btn'" class="px-4 py-2.5 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-xs font-semibold hover:bg-green-500/20 transition-all flex items-center gap-1 min-w-[80px]">
              {{ copiadoCampo === 'page_id' ? '✅ Copiado!' : '📋 Copiar' }}
            </button>
          </div>
        </div>

        <button @click="ocultarTokens" class="w-full py-3 px-6 bg-gradient-to-r from-slate-700/50 to-slate-800/50 border border-slate-600/50 text-slate-200 rounded-2xl text-sm font-semibold hover:from-slate-600 hover:border-slate-500/70 transition-all">
          Ocultar
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useMetaConfigStore } from '../../stores/metaConfig.js'

const metaStore = useMetaConfigStore()

const form = ref({
  page_access_token: '',
  app_secret:        '',
  ig_user_id:        '',
  ig_access_token:   '',
})

const show = ref({ pageToken: false, appSecret: false, igToken: false })

const fbConectado = computed(() =>
  !!(form.value.page_access_token && form.value.page_access_token !== '') ||
  fbTestResult.value?.ok === true
)
const igConectado = computed(() =>
  !!(form.value.ig_access_token && form.value.ig_access_token !== '') ||
  igTestResult.value?.ok === true
)

const guardando    = ref(false)
const msg          = ref('')
const fbTestando   = ref(false)
const igTestando   = ref(false)
const fbTestResult = ref(null)
const igTestResult = ref(null)

  // Reveal tokens
  const mostrarTokens = ref(false)
  const tokensReal = ref({})
  const copiadoCampo = ref('')

function _cargarForm() {
  if (!metaStore.config) return
  form.value = {
    page_access_token: metaStore.config.page_access_token ?? '',
    app_secret:        metaStore.config.app_secret        ?? '',
    ig_user_id:        metaStore.config.ig_user_id        ?? '',
    ig_access_token:   metaStore.config.ig_access_token   ?? '',
  }
}

async function guardar() {
  guardando.value = true
  msg.value = ''
  fbTestResult.value = null
  igTestResult.value = null
  try {
    await metaStore.saveConfig({ ...form.value })
    await metaStore.fetchConfig()
    _cargarForm()   // re-populates form with the masked tokens from the server
    msg.value = '✅ Configuración guardada correctamente'
  } catch {
    msg.value = '❌ Error al guardar la configuración'
  } finally {
    guardando.value = false
  }
}

async function probarFacebook() {
  fbTestando.value = true
  fbTestResult.value = null
  try { fbTestResult.value = await metaStore.testFacebook() }
  catch { fbTestResult.value = { ok: false } }
  finally { fbTestando.value = false }
}

async function probarInstagram() {
  igTestando.value = true
  igTestResult.value = null
  try { igTestResult.value = await metaStore.testInstagram() }
  catch { igTestResult.value = { ok: false } }
  finally { igTestando.value = false }
}

async function confirmarReveal() {
  const password = prompt('Confirma tu contraseña para ver los tokens de Meta.\nEsta acción queda registrada.')
  if (password === null) return  // cancelado

  mostrarTokens.value = true
  try {
    tokensReal.value = await metaStore.revealTokens(password)
  } catch (e) {
    const msg = e?.response?.data?.detail || e.message
    alert('No se pudieron revelar los tokens: ' + msg)
    mostrarTokens.value = false
  }
}

async function copiarToken(campo) {
  try {
    await navigator.clipboard.writeText(tokensReal.value[campo] || '')
    copiadoCampo.value = campo
    setTimeout(() => copiadoCampo.value = '', 2000)
  } catch (e) {
    alert('Error al copiar: ' + e.message)
  }
}

function ocultarTokens() {
  mostrarTokens.value = false
}

onMounted(() => metaStore.fetchConfig().then(_cargarForm))
</script>

<style scoped>
.btn-toggle-vis {
  padding: 0 0.75rem;
  background: #1a1a24;
  border: 1px solid #2a2a3a;
  border-radius: 10px;
  color: #64748b;
  cursor: pointer;
  font-size: 0.85rem;
  flex-shrink: 0;
  transition: color 0.15s;
}
.btn-toggle-vis:hover { color: #94a3b8; }

.msg-ok {
  padding: 0.5rem 0.875rem;
  border-radius: 10px;
  font-size: 0.8rem;
  background: rgba(34, 197, 94, 0.08);
  border: 1px solid rgba(34, 197, 94, 0.2);
  color: #4ade80;
}
.msg-err {
  padding: 0.5rem 0.875rem;
  border-radius: 10px;
  font-size: 0.8rem;
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.2);
  color: #f87171;
}

.copy-btn {
  min-width: 80px;
}
.copy-btn.copied {
  background: rgba(34, 197, 94, 0.2) !important;
  border-color: rgba(34, 197, 94, 0.4) !important;
  color: #4ade80 !important;
}
</style>
