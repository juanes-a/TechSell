<template>
  <div class="max-w-3xl mx-auto pb-24 px-6 sm:px-8 select-none bg-[#0a0a0f] min-h-screen font-sans">

    <header class="mb-12 pt-12 border-b border-[#2a2a3a]/50 pb-8">
      <div class="flex items-center gap-3 mb-3">
        <div class="p-2.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl">
          <svg viewBox="0 0 24 24" fill="currentColor" class="w-6 h-6 text-emerald-400">
            <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
          </svg>
        </div>
        <h1 class="text-3xl font-extrabold text-white tracking-tight">Configuración WhatsApp</h1>
      </div>
      <p class="text-slate-400 text-sm max-w-xl leading-relaxed">
        Conecta tu número de WhatsApp Business para que el bot responda automáticamente a tus clientes.
      </p>
    </header>

    <div class="bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden">
      <div class="px-8 py-6 border-b border-[#2a2a3a]/50 bg-gradient-to-r from-[#1a1a24] to-transparent flex items-center gap-4">
        <span class="text-2xl">📡</span>
        <div>
          <h2 class="text-base font-semibold text-slate-100">Estado de la Conexión</h2>
          <p class="text-xs text-slate-500 mt-0.5">Vincula tu WhatsApp escaneando el código QR</p>
        </div>
      </div>

      <div class="p-10">

        <!-- Cargando -->
        <div v-if="waLoading" style="display:flex;justify-content:center;align-items:center;padding:4rem 0">
          <div style="width:32px;height:32px;border:2px solid #2a2a3a;border-top-color:#22c55e;border-radius:50%;animation:spin .7s linear infinite"></div>
        </div>

        <!-- Conectado -->
        <div v-else-if="waStatus.connected" style="display:flex;flex-direction:column;align-items:center;gap:1.5rem;padding:2.5rem 0">
          <div style="display:flex;align-items:center;gap:10px">
            <span style="width:12px;height:12px;border-radius:50%;background:#22c55e;box-shadow:0 0 8px rgba(34,197,94,0.6);animation:pulse-green 2s ease infinite;display:inline-block"></span>
            <span style="color:#4ade80;font-weight:600;font-size:0.9rem">WhatsApp Conectado</span>
          </div>
          <div v-if="waStatus.number" style="padding:0.4rem 1rem;background:rgba(34,197,94,0.08);border:1px solid rgba(34,197,94,0.2);border-radius:12px">
            <span style="color:#86efac;font-family:monospace;font-size:0.875rem">+{{ waStatus.number }}</span>
          </div>
          <p style="color:#94a3b8;font-size:0.85rem;text-align:center;max-width:340px;line-height:1.6">
            Tu bot está activo y recibiendo mensajes. Los clientes que escriban serán atendidos automáticamente.
          </p>
          <div style="display:flex;align-items:center;gap:8px;padding:0.5rem 1rem;background:rgba(34,197,94,0.06);border:1px solid rgba(34,197,94,0.15);border-radius:10px">
            <span style="font-size:0.75rem;color:#64748b;font-family:monospace">{{ waStatus.instance_name }}</span>
          </div>
          <button @click="desconectarWa" :disabled="waLoading"
            style="padding:0.6rem 1.25rem;border-radius:12px;font-size:0.825rem;font-weight:600;color:#f87171;border:1px solid rgba(239,68,68,0.3);background:rgba(239,68,68,0.05);cursor:pointer;transition:all .15s"
            onmouseover="this.style.background='rgba(239,68,68,0.12)'" onmouseout="this.style.background='rgba(239,68,68,0.05)'">
            Desconectar WhatsApp
          </button>
        </div>

        <!-- No conectado -->
        <div v-else style="display:flex;flex-direction:column;align-items:center;gap:1.5rem;padding:2rem 0">

          <!-- Sin QR -->
          <template v-if="!waStatus.qr">
            <div style="width:72px;height:72px;border-radius:20px;background:rgba(34,197,94,0.08);border:1px solid rgba(34,197,94,0.2);display:flex;align-items:center;justify-content:center">
              <svg viewBox="0 0 24 24" fill="currentColor" style="width:36px;height:36px;color:#4ade80">
                <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
              </svg>
            </div>
            <div style="text-align:center">
              <h3 style="color:#e2e8f0;font-weight:600;font-size:0.95rem;margin-bottom:6px">Conecta tu WhatsApp Business</h3>
              <p style="color:#64748b;font-size:0.825rem;max-width:300px;line-height:1.6">Escanea el código QR con tu teléfono para que el bot empiece a responder automáticamente</p>
            </div>
            <button @click="conectarWa" :disabled="waLoading"
              style="display:flex;align-items:center;gap:8px;padding:0.75rem 1.5rem;border-radius:12px;font-size:0.875rem;font-weight:600;color:white;background:#16a34a;border:none;cursor:pointer;box-shadow:0 4px 14px rgba(22,163,74,0.25);transition:all .15s"
              onmouseover="this.style.background='#15803d'" onmouseout="this.style.background='#16a34a'">
              <svg viewBox="0 0 24 24" fill="currentColor" style="width:16px;height:16px">
                <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
              </svg>
              Conectar WhatsApp
            </button>
          </template>

          <!-- Con QR -->
          <template v-else>
            <div style="position:relative;padding:12px;background:white;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,0.5)">
              <img :src="waStatus.qr" alt="QR WhatsApp" style="width:220px;height:220px;display:block" />
              <div v-if="waCountdown <= 10" style="position:absolute;inset:0;background:rgba(0,0,0,0.65);border-radius:16px;display:flex;align-items:center;justify-content:center">
                <span style="color:white;font-weight:700;font-size:1.1rem">Expirando...</span>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:8px;font-size:0.825rem;color:#94a3b8">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="width:15px;height:15px;color:#fbbf24">
                <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
              </svg>
              QR válido por
              <span :style="waCountdown <= 10 ? 'color:#f87171;font-weight:700' : 'color:white;font-weight:600'">{{ waCountdown }}s</span>
            </div>
            <p style="color:#475569;font-size:0.775rem;text-align:center;max-width:260px;line-height:1.5">
              Abre WhatsApp → Dispositivos vinculados → Vincular un dispositivo
            </p>
          </template>
        </div>

      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import api from '../../api/index'

const waLoading   = ref(false)
const waCountdown = ref(60)
const waStatus    = ref({ connected: false, qr: null, number: null, instance_name: null })

let waPollingTimer   = null
let waCountdownTimer = null

function _iniciarPolling() {
  _detenerPolling()
  waCountdown.value = 60
  waCountdownTimer = setInterval(() => {
    waCountdown.value--
    if (waCountdown.value <= 0) {
      cargarEstadoWa()
      waCountdown.value = 60
    }
  }, 1000)
  waPollingTimer = setInterval(cargarEstadoWa, 30_000)
}

function _detenerPolling() {
  clearInterval(waPollingTimer)
  clearInterval(waCountdownTimer)
  waPollingTimer = null
  waCountdownTimer = null
}

async function cargarEstadoWa() {
  try {
    const res = await api.get('/canales/whatsapp/status')
    waStatus.value = res.data
    if (res.data.connected) _detenerPolling()
  } catch { /* sin instancia aún */ }
}

async function conectarWa() {
  waLoading.value = true
  try {
    const res = await api.post('/canales/whatsapp/connect')
    waStatus.value = res.data
    if (!res.data.connected) _iniciarPolling()
  } catch (e) {
    console.error('Error conectando WhatsApp:', e)
  } finally {
    waLoading.value = false
  }
}

async function desconectarWa() {
  waLoading.value = true
  _detenerPolling()
  try {
    await api.delete('/canales/whatsapp/disconnect')
    waStatus.value = { connected: false, qr: null, number: null, instance_name: null }
  } catch (e) {
    console.error('Error desconectando WhatsApp:', e)
  } finally {
    waLoading.value = false
  }
}

onMounted(cargarEstadoWa)
onUnmounted(_detenerPolling)
</script>

<style scoped>
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes pulse-green {
  0%, 100% { box-shadow: 0 0 0 0 rgba(34,197,94,0.4); }
  50%       { box-shadow: 0 0 0 6px rgba(34,197,94,0); }
}
</style>
