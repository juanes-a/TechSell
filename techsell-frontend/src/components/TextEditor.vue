<script setup>
import { ref } from 'vue'
import { usePublicacionesStore } from '../stores/publicaciones'

const props = defineProps({
  publicacionId: { type: Number, required: true },
  modelValue:    { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const pubStore    = usePublicacionesStore()
const regenerando = ref(false)

async function regenerarTexto() {
  regenerando.value = true
  try {
    const pub = await pubStore.regenerarTexto(props.publicacionId)
    emit('update:modelValue', pub.texto_generado || '')
  } catch (e) {
    console.error('Error regenerando texto:', e)
  } finally {
    regenerando.value = false
  }
}
</script>

<template>
  <section>
    <div class="flex items-center justify-between mb-3">
      <h3 class="text-sm font-semibold text-purple-400 uppercase tracking-wider">Texto</h3>
      <button @click="regenerarTexto" :disabled="regenerando"
        class="flex items-center gap-1 text-xs px-3 py-1.5 rounded-lg font-medium transition-colors"
        :class="regenerando
          ? 'bg-gray-700 text-gray-400 cursor-not-allowed'
          : 'bg-purple-700 hover:bg-purple-600 text-white'">
        <span v-if="regenerando" class="animate-spin inline-block">⟳</span>
        <span v-else>✨</span>
        {{ regenerando ? 'Regenerando...' : 'Regenerar con IA' }}
      </button>
    </div>
    <textarea
      :value="modelValue"
      @input="emit('update:modelValue', $event.target.value)"
      rows="6"
      class="w-full text-sm text-white rounded-xl px-4 py-3 border border-gray-600 focus:outline-none focus:border-purple-500 resize-none leading-relaxed"
      style="background:#0f172a"
      placeholder="Texto de la publicación..." />
    <p class="text-right text-xs text-gray-500 mt-1">{{ (modelValue || '').length }} caracteres</p>
  </section>
</template>
