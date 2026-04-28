import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/index.js'

export const useMetaConfigStore = defineStore('metaConfig', () => {
  const config  = ref(null)
  const loading = ref(false)
  const error   = ref(null)

  async function fetchConfig() {
    loading.value = true
    error.value   = null
    try {
      const { data } = await api.get('/canales/meta')
      config.value = data
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  async function saveConfig(payload) {
    const { data } = await api.put('/canales/meta', payload)
    config.value = data
    return data
  }

  async function testFacebook() {
    const { data } = await api.post('/canales/meta/test/facebook')
    return data
  }

  async function testInstagram() {
    const { data } = await api.post('/canales/meta/test/instagram')
    return data
  }

  async function revealTokens(password) {
    const { data } = await api.post('/canales/meta/revelar', { password })
    return data
  }

  async function desconectarFacebook() {
    await api.delete('/canales/meta/facebook')
    await fetchConfig()
  }

  async function desconectarInstagram() {
    await api.delete('/canales/meta/instagram')
    await fetchConfig()
  }

  return {
    config,
    loading,
    error,
    fetchConfig,
    saveConfig,
    testFacebook,
    testInstagram,
    revealTokens,
    desconectarFacebook,
    desconectarInstagram,
  }
})
