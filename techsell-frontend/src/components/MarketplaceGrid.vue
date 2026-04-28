<template>
  <div class="space-y-6">

      <!-- Header: título + toggle grid/list -->
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-2xl font-bold text-white">Publicaciones</h1>
          <p class="text-slate-400 text-sm mt-0.5">{{ filteredProducts.length }} resultado{{ filteredProducts.length !== 1 ? 's' : '' }}</p>
        </div>
        <div class="flex gap-2">
          <button
            @click="viewMode = 'grid'"
            :class="[
              'p-2 rounded-lg border transition-all duration-200',
              viewMode === 'grid'
                ? 'bg-purple-600 border-purple-600 text-white'
                : 'bg-[#1e293b] border-[#334155] text-slate-400 hover:text-white hover:border-slate-500'
            ]"
            title="Vista cuadrícula"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z" />
            </svg>
          </button>
          <button
            @click="viewMode = 'list'"
            :class="[
              'p-2 rounded-lg border transition-all duration-200',
              viewMode === 'list'
                ? 'bg-purple-600 border-purple-600 text-white'
                : 'bg-[#1e293b] border-[#334155] text-slate-400 hover:text-white hover:border-slate-500'
            ]"
            title="Vista lista"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 6h16M4 10h16M4 14h16M4 18h16" />
            </svg>
          </button>
        </div>
      </div>

      <!-- Filtros de estado -->
      <div class="flex flex-wrap gap-2">
        <button
          v-for="filter in filterConfig"
          :key="filter.id"
          @click="activeFilter = filter.id"
          :class="[
            'px-4 py-1.5 rounded-full border text-sm font-medium transition-all duration-200',
            filter.colorClass,
            activeFilter === filter.id
              ? 'ring-2 ring-offset-2 ring-offset-[#0f172a] ' + filter.ringClass
              : 'opacity-70 hover:opacity-100'
          ]"
        >
          {{ filter.label }}
          <span class="ml-1.5 opacity-75">({{ filter.count }})</span>
        </button>
      </div>

      <!-- Contenido -->
      <Transition name="view-switch" mode="out-in">

        <!-- Vista GRID -->
        <TransitionGroup
          v-if="viewMode === 'grid'"
          key="grid"
          tag="div"
          name="card"
          class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5"
        >
          <div
            v-for="product in filteredProducts"
            :key="product.id"
            class="group relative bg-[#1e293b] border border-[#334155] rounded-xl overflow-hidden
                   transition-all duration-300 hover:scale-[1.02] hover:shadow-[0_0_28px_rgba(168,85,247,0.25)]
                   hover:border-purple-500/40"
          >
            <!-- Foto -->
            <div class="aspect-square overflow-hidden bg-[#0f172a]">
              <img
                v-if="product.imagen_url"
                :src="product.imagen_url"
                :alt="product.nombre"
                class="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div v-else class="w-full h-full flex items-center justify-center">
                <svg class="w-12 h-12 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
              </div>
            </div>

            <!-- Badge estado (esquina superior derecha sobre la foto) -->
            <div class="absolute top-2.5 right-2.5">
              <StatusBadge :estado="product.estado" />
            </div>

            <!-- Info -->
            <div class="p-4 space-y-3">
              <div>
                <h3 class="font-bold text-white text-sm leading-snug line-clamp-2">{{ product.nombre }}</h3>
                <p class="text-slate-400 text-xs mt-0.5">{{ product.categoria }} · {{ product.marca }}</p>
              </div>
              <div class="flex items-center justify-between">
                <span class="text-purple-400 font-bold text-lg">{{ formatPrice(product.precio) }}</span>
                <span v-if="product.precio_negociable"
                  class="text-xs text-slate-400 border border-slate-600 rounded px-1.5 py-0.5">
                  Negociable
                </span>
              </div>

              <!-- Acciones / Confirmar borrado -->
              <Transition name="confirm" mode="out-in">
                <div v-if="deletingId === product.id" key="confirm"
                  class="flex items-center gap-2 pt-2 border-t border-[#334155]">
                  <span class="text-slate-300 text-xs flex-1">¿Eliminar publicación?</span>
                  <button
                    @click="confirmDelete(product.id)"
                    class="px-3 py-1 text-xs font-semibold bg-red-600 hover:bg-red-700 text-white rounded-md transition-colors"
                  >Sí</button>
                  <button
                    @click="deletingId = null"
                    class="px-3 py-1 text-xs font-semibold bg-[#334155] hover:bg-slate-600 text-white rounded-md transition-colors"
                  >No</button>
                </div>
                <div v-else key="actions" class="flex gap-2">
                  <button
                    @click="$emit('view', product.id)"
                    class="flex-1 flex items-center justify-center gap-1.5 py-1.5 text-xs font-semibold
                           bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                    </svg>
                    Ver
                  </button>
                  <button
                    @click="deletingId = product.id"
                    class="p-1.5 text-red-400 border border-red-500/30 bg-red-500/10 hover:bg-red-500/20
                           rounded-lg transition-colors"
                    title="Eliminar"
                  >
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              </Transition>
            </div>
          </div>
        </TransitionGroup>

        <!-- Vista LISTA -->
        <TransitionGroup
          v-else
          key="list"
          tag="div"
          name="card"
          class="flex flex-col gap-3"
        >
          <div
            v-for="product in filteredProducts"
            :key="product.id"
            class="group bg-[#1e293b] border border-[#334155] rounded-xl overflow-hidden
                   transition-all duration-300 hover:shadow-[0_0_20px_rgba(168,85,247,0.2)]
                   hover:border-purple-500/40"
          >
            <div class="flex items-center gap-4 p-4">
              <!-- Miniatura -->
              <div class="w-20 h-20 flex-shrink-0 rounded-lg overflow-hidden bg-[#0f172a]">
                <img
                  v-if="product.imagen_url"
                  :src="product.imagen_url"
                  :alt="product.nombre"
                  class="w-full h-full object-cover"
                />
                <div v-else class="w-full h-full flex items-center justify-center">
                  <svg class="w-8 h-8 text-slate-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                      d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                  </svg>
                </div>
              </div>

              <!-- Datos -->
              <div class="flex-1 min-w-0">
                <h3 class="font-bold text-white truncate">{{ product.nombre }}</h3>
                <p class="text-slate-400 text-sm">{{ product.categoria }} · {{ product.marca }}</p>
                <div class="flex items-center gap-2 mt-1">
                  <span class="text-purple-400 font-bold">{{ formatPrice(product.precio) }}</span>
                  <span v-if="product.precio_negociable"
                    class="text-xs text-slate-400 border border-slate-600 rounded px-1.5 py-0.5">
                    Negociable
                  </span>
                </div>
              </div>

              <!-- Badge + Acciones -->
              <div class="flex items-center gap-3 flex-shrink-0">
                <StatusBadge :estado="product.estado" />

                <Transition name="confirm" mode="out-in">
                  <div v-if="deletingId === product.id" key="confirm"
                    class="flex items-center gap-2">
                    <span class="text-slate-300 text-xs whitespace-nowrap">¿Eliminar?</span>
                    <button
                      @click="confirmDelete(product.id)"
                      class="px-3 py-1 text-xs font-semibold bg-red-600 hover:bg-red-700 text-white rounded-md transition-colors"
                    >Sí</button>
                    <button
                      @click="deletingId = null"
                      class="px-3 py-1 text-xs font-semibold bg-[#334155] hover:bg-slate-600 text-white rounded-md transition-colors"
                    >No</button>
                  </div>
                  <div v-else key="actions" class="flex gap-2">
                    <button
                      @click="$emit('view', product.id)"
                      class="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold
                             bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors"
                    >
                      <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                          d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                          d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                      </svg>
                      Ver
                    </button>
                    <button
                      @click="deletingId = product.id"
                      class="p-1.5 text-red-400 border border-red-500/30 bg-red-500/10 hover:bg-red-500/20
                             rounded-lg transition-colors"
                      title="Eliminar"
                    >
                      <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                    </button>
                  </div>
                </Transition>
              </div>
            </div>
          </div>
        </TransitionGroup>

      </Transition>

      <!-- Empty state -->
      <div v-if="filteredProducts.length === 0"
        class="flex flex-col items-center justify-center py-16 text-slate-500">
        <svg class="w-14 h-14 mb-4 opacity-40" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <p class="text-lg font-medium">Sin publicaciones</p>
        <p class="text-sm mt-1">No hay publicaciones con este filtro.</p>
      </div>

  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

// ── Sub-componente badge inline ────────────────────────────────────────────
const StatusBadge = {
  props: { estado: String },
  template: `
    <span :class="badgeClass" class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold border">
      <span v-if="estado === 'en_proceso'" class="w-1.5 h-1.5 rounded-full bg-current animate-pulse"></span>
      {{ label }}
    </span>
  `,
  computed: {
    label() {
      return { publicado: 'Publicado', en_proceso: 'En proceso', con_error: 'Con error' }[this.estado] ?? this.estado
    },
    badgeClass() {
      return {
        publicado:  'bg-green-500/20  text-green-400  border-green-500/30',
        en_proceso: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
        con_error:  'bg-red-500/20    text-red-400    border-red-500/30',
      }[this.estado] ?? 'bg-slate-500/20 text-slate-400 border-slate-500/30'
    }
  }
}

// ── Props / Emits ──────────────────────────────────────────────────────────
const props = defineProps({
  products: {
    type: Array,
    default: () => []
    // Cada item: { id, nombre, categoria, marca, precio, estado, imagen_url, precio_negociable }
    // estado: 'publicado' | 'en_proceso' | 'con_error'
  }
})

const emit = defineEmits(['delete', 'view'])

// ── Estado local ───────────────────────────────────────────────────────────
const viewMode   = ref('grid')   // 'grid' | 'list'
const activeFilter = ref('todos')
const deletingId = ref(null)

// ── Filtros ────────────────────────────────────────────────────────────────
const counts = computed(() => ({
  todos:      props.products.length,
  publicado:  props.products.filter(p => p.estado === 'publicado').length,
  en_proceso: props.products.filter(p => p.estado === 'en_proceso').length,
  con_error:  props.products.filter(p => p.estado === 'con_error').length,
}))

const filterConfig = computed(() => [
  {
    id: 'todos',
    label: 'Todos',
    count: counts.value.todos,
    colorClass: 'bg-purple-500/20 text-purple-400 border-purple-500/30 hover:bg-purple-500/30',
    ringClass: 'ring-purple-500',
  },
  {
    id: 'publicado',
    label: 'Publicados',
    count: counts.value.publicado,
    colorClass: 'bg-green-500/20 text-green-400 border-green-500/30 hover:bg-green-500/30',
    ringClass: 'ring-green-500',
  },
  {
    id: 'en_proceso',
    label: 'En proceso',
    count: counts.value.en_proceso,
    colorClass: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30 hover:bg-yellow-500/30',
    ringClass: 'ring-yellow-500',
  },
  {
    id: 'con_error',
    label: 'Con error',
    count: counts.value.con_error,
    colorClass: 'bg-red-500/20 text-red-400 border-red-500/30 hover:bg-red-500/30',
    ringClass: 'ring-red-500',
  },
])

const filteredProducts = computed(() => {
  if (activeFilter.value === 'todos') return props.products
  return props.products.filter(p => p.estado === activeFilter.value)
})

// ── Helpers ────────────────────────────────────────────────────────────────
function formatPrice(price) {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
  }).format(price)
}

function confirmDelete(id) {
  deletingId.value = null
  emit('delete', id)
}
</script>

<style scoped>
/* ── Transición cambio de vista (grid ↔ list) ── */
.view-switch-enter-active,
.view-switch-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.view-switch-enter-from { opacity: 0; transform: translateY(8px); }
.view-switch-leave-to   { opacity: 0; transform: translateY(-8px); }

/* ── Transición cards en TransitionGroup ── */
.card-enter-active { transition: opacity 0.25s ease, transform 0.25s ease; }
.card-leave-active { transition: opacity 0.2s ease, transform 0.2s ease; position: absolute; }
.card-enter-from   { opacity: 0; transform: scale(0.95) translateY(6px); }
.card-leave-to     { opacity: 0; transform: scale(0.95); }
.card-move         { transition: transform 0.3s ease; }

/* ── Transición confirmación borrado ── */
.confirm-enter-active,
.confirm-leave-active { transition: opacity 0.15s ease, transform 0.15s ease; }
.confirm-enter-from   { opacity: 0; transform: translateX(6px); }
.confirm-leave-to     { opacity: 0; transform: translateX(-6px); }
</style>
