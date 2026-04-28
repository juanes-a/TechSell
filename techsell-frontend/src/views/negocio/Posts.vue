<template>
  <div>
    <!-- ═══ HEADER ═══ -->
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-2xl font-bold text-white">📝 Posts</h1>
      <div class="flex items-center gap-3">
        <!-- Vista toggle — siempre visible, persiste entre tabs -->
        <div class="flex items-center rounded-xl border border-gray-700 overflow-hidden" style="background:#1e293b">
          <button @click="vistaActual = 'lista'"
            :class="vistaActual === 'lista' ? 'bg-purple-600 text-white' : 'text-gray-400 hover:text-white'"
            class="px-3 py-2 text-sm font-medium transition-all duration-200">
            📋 Lista
          </button>
          <button @click="vistaActual = 'preview'"
            :class="vistaActual === 'preview' ? 'bg-purple-600 text-white' : 'text-gray-400 hover:text-white'"
            class="px-3 py-2 text-sm font-medium transition-all duration-200">
            🎨 Preview
          </button>
        </div>
        <button @click="mostrarGenerador = true"
          style="background:#a855f7"
          class="hover:opacity-90 text-white px-4 py-2 rounded-xl text-sm font-semibold transition-all">
          ✨ Nuevo Post
        </button>
      </div>
    </div>

    <!-- Toast -->
    <transition name="toast">
      <div v-if="toast"
        class="fixed top-6 right-6 z-50 px-5 py-3 rounded-xl text-white text-sm font-medium shadow-2xl"
        :style="toast.tipo === 'error' ? 'background:#dc2626' : 'background:#7c3aed'">
        {{ toast.msg }}
      </div>
    </transition>

    <!-- ═══ TABS: Borradores → Programadas → Publicadas ═══ -->
    <div class="flex gap-1 mb-6 p-1 rounded-xl border border-gray-700" style="background:#1e293b; width:fit-content">
      <button v-for="t in tabs" :key="t.key"
        @click="cambiarTab(t.key)"
        :class="tabActual === t.key
          ? 'bg-purple-600 text-white shadow'
          : 'text-gray-400 hover:text-white hover:bg-gray-700'"
        class="px-5 py-2 rounded-lg text-sm font-medium transition-all duration-200">
        {{ t.label }}
        <span v-if="t.count !== null"
          class="ml-2 text-xs px-2 py-0.5 rounded-full"
          :class="tabActual === t.key ? 'bg-purple-800 text-purple-200' : 'bg-gray-700 text-gray-400'">
          {{ t.count }}
        </span>
      </button>
    </div>

    <!-- ═══ TAB: BORRADORES ═══ -->
    <div v-if="tabActual === 'borradores'">
      <div v-if="store.cargandoBorradores" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!postsBorradores.length" class="text-center py-20">
        <div class="text-6xl mb-4">📝</div>
        <p class="text-gray-400 text-lg">Sin borradores de posts</p>
        <p class="text-gray-500 text-sm mt-1">Los posts generados con IA aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in postsBorradores" :key="pub.id"
          class="rounded-2xl border border-gray-700 p-4 flex gap-4"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-14 h-14 rounded-xl overflow-hidden relative" style="background:#0f172a">
            <img v-if="pub.imagen_url" :src="pub.imagen_url" class="w-full h-full object-cover" />
            <div v-else class="w-full h-full flex items-center justify-center text-2xl">📝</div>
            <div v-if="isCarousel(pub)"
              class="absolute bottom-0.5 right-0.5 bg-black/70 rounded text-white text-[9px] px-0.5 leading-4">
              ⊞{{ pub.media_attachments.length }}
            </div>
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1">
              <span class="text-xs font-medium px-2 py-0.5 rounded-full"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘 Facebook' : '📸 Instagram' }}
              </span>
              <span class="text-xs px-2 py-0.5 rounded-full bg-gray-700 text-gray-300">📝 Borrador</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">{{ pub.texto_generado }}</p>
          </div>
          <div class="flex-shrink-0 flex items-start gap-1">
            <button @click="abrirEditar(pub, 'borradores')" class="btn-icon hover:text-purple-400" title="Editar">✏️</button>
            <button @click="publicarYa(pub)" class="btn-icon hover:text-green-400" title="Publicar">📤</button>
            <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        <div v-for="pub in postsBorradores" :key="pub.id"
          class="rounded-2xl border border-gray-700 overflow-hidden flex flex-col"
          style="background:#1e293b">
          <div class="relative aspect-square overflow-hidden" style="background:#0f172a">
            <!-- Carousel -->
            <template v-if="isCarousel(pub)">
              <div class="absolute inset-0 overflow-hidden">
                <div class="carousel-track h-full"
                  :style="{ transform: `translateX(-${(carouselIdx[pub.id] || 0) * 100}%)` }">
                  <div v-for="(media, i) in pub.media_attachments" :key="i"
                    class="carousel-slide">
                    <img v-if="media.media_type !== 'video'" :src="media.url" class="w-full h-full object-cover" />
                    <video v-else :src="media.url" muted loop class="w-full h-full object-cover"></video>
                  </div>
                </div>
              </div>
              <!-- Arrows -->
              <button v-if="(carouselIdx[pub.id] || 0) > 0"
                @click.stop="prevSlide(pub)"
                class="carousel-arrow left-1">‹</button>
              <button v-if="(carouselIdx[pub.id] || 0) < pub.media_attachments.length - 1"
                @click.stop="nextSlide(pub)"
                class="carousel-arrow right-1">›</button>
              <!-- Dots -->
              <div class="absolute bottom-2 left-0 right-0 flex justify-center gap-1">
                <span v-for="(_, i) in pub.media_attachments" :key="i"
                  class="w-1.5 h-1.5 rounded-full transition-all"
                  :class="(carouselIdx[pub.id] || 0) === i ? 'bg-white scale-110' : 'bg-white/40'"></span>
              </div>
              <!-- Carousel badge -->
              <div class="absolute top-2 right-2 bg-black/60 rounded-lg px-1.5 py-0.5 text-xs text-white flex items-center gap-0.5">
                <span>⊞</span><span>{{ pub.media_attachments.length }}</span>
              </div>
            </template>
            <!-- Single image -->
            <template v-else>
              <img v-if="pub.imagen_url" :src="pub.imagen_url" class="absolute inset-0 w-full h-full object-cover" />
              <div v-else class="absolute inset-0 flex items-center justify-center text-5xl">📝</div>
            </template>
            <div class="absolute top-2 left-2">
              <span class="text-xs font-medium px-1.5 py-0.5 rounded-full shadow"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘' : '📸' }}
              </span>
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p class="text-gray-300 text-sm line-clamp-3 leading-relaxed flex-1">{{ pub.texto_generado }}</p>
            <div class="flex items-center justify-end gap-1 pt-2 border-t border-gray-700/60">
              <button @click="abrirEditar(pub, 'borradores')" class="btn-icon hover:text-purple-400" title="Editar">✏️</button>
              <button @click="publicarYa(pub)" class="btn-icon hover:text-green-400" title="Publicar">📤</button>
              <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ TAB: PROGRAMADAS ═══ -->
    <div v-else-if="tabActual === 'programadas'">
      <div v-if="store.cargandoProgramadas" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!postsProgramadas.length" class="text-center py-20">
        <div class="text-6xl mb-4">📅</div>
        <p class="text-gray-400 text-lg">Sin posts programados</p>
        <p class="text-gray-500 text-sm mt-1">Los posts con fecha programada aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in postsProgramadas" :key="pub.id"
          class="rounded-2xl border p-4 flex gap-4 transition-colors"
          :class="pub.estado === 'lista' ? 'border-purple-600 shadow shadow-purple-900/30' : 'border-gray-700'"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-14 h-14 rounded-xl overflow-hidden relative" style="background:#0f172a">
            <img v-if="pub.imagen_url" :src="pub.imagen_url" class="w-full h-full object-cover" />
            <div v-else class="w-full h-full flex items-center justify-center text-2xl">
              {{ pub.estado === 'lista' ? '🎨' : '🕐' }}
            </div>
            <div v-if="isCarousel(pub)"
              class="absolute bottom-0.5 right-0.5 bg-black/70 rounded text-white text-[9px] px-0.5 leading-4">
              ⊞{{ pub.media_attachments.length }}
            </div>
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1 flex-wrap">
              <span class="text-xs font-medium px-2 py-0.5 rounded-full"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘 Facebook' : '📸 Instagram' }}
              </span>
              <span v-if="pub.estado === 'lista'"
                class="text-xs px-2 py-0.5 rounded-full bg-purple-900 text-purple-300 flex items-center gap-1">
                <span class="w-1.5 h-1.5 rounded-full bg-purple-400 animate-pulse inline-block"></span>
                Lista para revisar
              </span>
              <span v-else-if="pub.estado === 'programada'"
                class="text-xs px-2 py-0.5 rounded-full bg-yellow-900 text-yellow-300">📅 Programada</span>
              <span v-if="pub.publicar_en" class="text-xs text-gray-400">→ {{ formatFechaCompleta(pub.publicar_en) }}</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">
              {{ pub.texto_generado || 'Texto se generará antes de publicar' }}
            </p>
            <div class="flex items-center gap-2 mt-1 flex-wrap">
              <p v-if="pub.piloto_id" class="text-xs text-gray-600">Piloto #{{ pub.piloto_id }}</p>
              <span v-if="pub.costo_usd"
                class="text-xs px-2 py-0.5 rounded-full font-medium"
                style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
                💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
              </span>
            </div>
          </div>
          <div class="flex-shrink-0 flex items-start gap-1">
            <button @click="abrirEditar(pub, 'programadas')" class="btn-icon hover:text-purple-400" title="Editar">✏️</button>
            <button @click="publicarYa(pub)" class="btn-icon hover:text-green-400" title="Publicar">📤</button>
            <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        <div v-for="pub in postsProgramadas" :key="pub.id"
          class="rounded-2xl overflow-hidden flex flex-col border"
          :class="pub.estado === 'lista' ? 'border-purple-600' : 'border-gray-700'"
          style="background:#1e293b">
          <div class="relative aspect-square overflow-hidden" style="background:#0f172a">
            <!-- Carousel -->
            <template v-if="isCarousel(pub)">
              <div class="absolute inset-0 overflow-hidden">
                <div class="carousel-track h-full"
                  :style="{ transform: `translateX(-${(carouselIdx[pub.id] || 0) * 100}%)` }">
                  <div v-for="(media, i) in pub.media_attachments" :key="i"
                    class="carousel-slide">
                    <img v-if="media.media_type !== 'video'" :src="media.url" class="w-full h-full object-cover" />
                    <video v-else :src="media.url" muted loop class="w-full h-full object-cover"></video>
                  </div>
                </div>
              </div>
              <button v-if="(carouselIdx[pub.id] || 0) > 0"
                @click.stop="prevSlide(pub)"
                class="carousel-arrow left-1">‹</button>
              <button v-if="(carouselIdx[pub.id] || 0) < pub.media_attachments.length - 1"
                @click.stop="nextSlide(pub)"
                class="carousel-arrow right-1">›</button>
              <div class="absolute bottom-2 left-0 right-0 flex justify-center gap-1">
                <span v-for="(_, i) in pub.media_attachments" :key="i"
                  class="w-1.5 h-1.5 rounded-full transition-all"
                  :class="(carouselIdx[pub.id] || 0) === i ? 'bg-white scale-110' : 'bg-white/40'"></span>
              </div>
              <div class="absolute top-2 right-2 bg-black/60 rounded-lg px-1.5 py-0.5 text-xs text-white flex items-center gap-0.5">
                <span>⊞</span><span>{{ pub.media_attachments.length }}</span>
              </div>
            </template>
            <!-- Single -->
            <template v-else>
              <img v-if="pub.imagen_url" :src="pub.imagen_url" class="absolute inset-0 w-full h-full object-cover" />
              <div v-else class="absolute inset-0 flex items-center justify-center text-5xl">
                {{ pub.estado === 'lista' ? '🎨' : '🕐' }}
              </div>
              <div class="absolute top-2 right-2">
                <span v-if="pub.estado === 'lista'"
                  class="text-xs px-1.5 py-0.5 rounded-full bg-purple-900 text-purple-300 flex items-center gap-1">
                  <span class="w-1.5 h-1.5 rounded-full bg-purple-400 animate-pulse inline-block"></span>
                  Lista
                </span>
                <span v-else class="text-xs px-1.5 py-0.5 rounded-full bg-yellow-900 text-yellow-300">📅</span>
              </div>
            </template>
            <div class="absolute top-2 left-2">
              <span class="text-xs font-medium px-1.5 py-0.5 rounded-full shadow"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘' : '📸' }}
              </span>
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p v-if="pub.publicar_en" class="text-xs text-gray-500">→ {{ formatFechaCompleta(pub.publicar_en) }}</p>
            <p class="text-gray-300 text-sm line-clamp-3 leading-relaxed flex-1">
              {{ pub.texto_generado || 'Texto se generará antes de publicar' }}
            </p>
            <span v-if="pub.costo_usd" class="text-xs self-start px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
            <div class="flex items-center justify-end gap-1 pt-2 border-t border-gray-700/60">
              <button @click="abrirEditar(pub, 'programadas')" class="btn-icon hover:text-purple-400" title="Editar">✏️</button>
              <button @click="publicarYa(pub)" class="btn-icon hover:text-green-400" title="Publicar">📤</button>
              <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ TAB: PUBLICADAS ═══ -->
    <div v-else-if="tabActual === 'publicadas'">
      <div v-if="store.cargando" class="flex justify-center py-20">
        <div class="animate-spin rounded-full h-10 w-10 border-t-2 border-purple-500"></div>
      </div>
      <div v-else-if="!postsPublicadas.length" class="text-center py-20">
        <div class="text-6xl mb-4">📭</div>
        <p class="text-gray-400 text-lg">No hay posts publicados aún</p>
        <p class="text-gray-500 text-sm mt-1">Los posts enviados a Facebook/Instagram aparecerán aquí</p>
      </div>

      <!-- Lista -->
      <div v-else-if="vistaActual === 'lista'" class="space-y-3">
        <div v-for="pub in postsPublicadas" :key="pub.id"
          class="rounded-2xl border border-gray-700 p-4 flex gap-4"
          style="background:#1e293b">
          <div class="flex-shrink-0 w-14 h-14 rounded-xl overflow-hidden relative" style="background:#0f172a">
            <img v-if="pub.imagen_url" :src="pub.imagen_url" class="w-full h-full object-cover" />
            <div v-else class="w-full h-full flex items-center justify-center text-2xl">📝</div>
            <div v-if="isCarousel(pub)"
              class="absolute bottom-0.5 right-0.5 bg-black/70 rounded text-white text-[9px] px-0.5 leading-4">
              ⊞{{ pub.media_attachments.length }}
            </div>
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1">
              <span class="text-xs font-medium px-2 py-0.5 rounded-full"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘 Facebook' : '📸 Instagram' }}
              </span>
              <span class="text-xs px-2 py-0.5 rounded-full bg-green-900 text-green-300">✅ Publicado</span>
              <span v-if="pub.publicado_en" class="text-xs text-gray-500">{{ formatFecha(pub.publicado_en) }}</span>
            </div>
            <p class="text-gray-300 text-sm line-clamp-2 leading-relaxed">{{ pub.texto_generado }}</p>
            <span v-if="pub.costo_usd" class="inline-flex items-center gap-1 mt-1 text-xs px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
          </div>
          <div class="flex-shrink-0 flex items-start">
            <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
          </div>
        </div>
      </div>

      <!-- Preview -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        <div v-for="pub in postsPublicadas" :key="pub.id"
          class="rounded-2xl border border-gray-700 overflow-hidden flex flex-col"
          style="background:#1e293b">
          <div class="relative aspect-square overflow-hidden" style="background:#0f172a">
            <!-- Carousel -->
            <template v-if="isCarousel(pub)">
              <div class="absolute inset-0 overflow-hidden">
                <div class="carousel-track h-full"
                  :style="{ transform: `translateX(-${(carouselIdx[pub.id] || 0) * 100}%)` }">
                  <div v-for="(media, i) in pub.media_attachments" :key="i"
                    class="carousel-slide">
                    <img v-if="media.media_type !== 'video'" :src="media.url" class="w-full h-full object-cover" />
                    <video v-else :src="media.url" muted loop class="w-full h-full object-cover"></video>
                  </div>
                </div>
              </div>
              <button v-if="(carouselIdx[pub.id] || 0) > 0"
                @click.stop="prevSlide(pub)"
                class="carousel-arrow left-1">‹</button>
              <button v-if="(carouselIdx[pub.id] || 0) < pub.media_attachments.length - 1"
                @click.stop="nextSlide(pub)"
                class="carousel-arrow right-1">›</button>
              <div class="absolute bottom-2 left-0 right-0 flex justify-center gap-1">
                <span v-for="(_, i) in pub.media_attachments" :key="i"
                  class="w-1.5 h-1.5 rounded-full transition-all"
                  :class="(carouselIdx[pub.id] || 0) === i ? 'bg-white scale-110' : 'bg-white/40'"></span>
              </div>
              <div class="absolute top-2 right-2 bg-black/60 rounded-lg px-1.5 py-0.5 text-xs text-white flex items-center gap-0.5">
                <span>⊞</span><span>{{ pub.media_attachments.length }}</span>
              </div>
            </template>
            <!-- Single -->
            <template v-else>
              <img v-if="pub.imagen_url" :src="pub.imagen_url" class="absolute inset-0 w-full h-full object-cover" />
              <div v-else class="absolute inset-0 flex items-center justify-center text-5xl">📝</div>
            </template>
            <div class="absolute top-2 left-2">
              <span class="text-xs font-medium px-1.5 py-0.5 rounded-full shadow"
                :class="pub.plataforma === 'facebook' ? 'bg-blue-900 text-blue-300' : 'bg-pink-900 text-pink-300'">
                {{ pub.plataforma === 'facebook' ? '📘' : '📸' }}
              </span>
            </div>
          </div>
          <div class="p-3 flex-1 flex flex-col gap-2">
            <p class="text-gray-300 text-sm line-clamp-3 leading-relaxed flex-1">{{ pub.texto_generado }}</p>
            <span v-if="pub.costo_usd" class="text-xs self-start px-2 py-0.5 rounded-full font-medium"
              style="background:rgba(22,163,74,0.15); color:#4ade80; border:1px solid rgba(22,163,74,0.3)">
              💰 ${{ Number(pub.costo_usd).toFixed(4) }} USD
            </span>
            <div class="flex items-center justify-between pt-2 border-t border-gray-700/60">
              <span class="text-xs text-gray-500">{{ pub.publicado_en ? formatFecha(pub.publicado_en) : '' }}</span>
              <button @click="eliminar(pub)" class="btn-icon hover:text-red-400" title="Eliminar">🗑️</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═══ MODAL: Nuevo Post ═══ -->
    <CrearPublicacionModal
      v-if="mostrarGenerador"
      v-model="mostrarGenerador"
      tipo="post"
      @creada="onCreada"
    />

    <!-- ═══ EDITAR MODAL ═══ -->
    <EditarPublicacionModal
      v-if="pubEditando"
      :publicacion="pubEditando"
      :tab="tabEdicion"
      @cerrar="pubEditando = null"
      @guardado="onGuardado"
    />

    <!-- ═══ PUBLICANDO MODAL ═══ -->
    <PublicandoModal
      v-if="pubPublicando"
      ref="modalPublicando"
      :publicacion="pubPublicando"
      tipo="post"
      @done="onPublicadoExito"
      @cerrar-error="pubPublicando = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { usePublicacionesStore } from '../../stores/publicaciones'
import { useProductosStore } from '../../stores/productos'
import { useNotificacionesStore } from '../../stores/notificaciones'
import EditarPublicacionModal from '../../components/EditarPublicacionModal.vue'
import CrearPublicacionModal from '../../components/CrearPublicacionModal.vue'
import PublicandoModal from '../../components/PublicandoModal.vue'

const route  = useRoute()
const router = useRouter()
const store  = usePublicacionesStore()
const productosStore      = useProductosStore()
const notificacionesStore = useNotificacionesStore()

// ── State ──────────────────────────────────────────────────────────────────
const vistaActual      = ref('preview')   // default preview, persiste entre tabs
const mostrarGenerador = ref(false)
const pubEditando      = ref(null)
const tabEdicion       = ref('borradores')
const toast            = ref(null)

// Carousel state: { [pubId]: currentIndex }
const carouselIdx = ref({})

function isCarousel(pub) {
  return Array.isArray(pub.media_attachments) && pub.media_attachments.length > 1
}

function prevSlide(pub) {
  const cur = carouselIdx.value[pub.id] || 0
  if (cur > 0) carouselIdx.value = { ...carouselIdx.value, [pub.id]: cur - 1 }
}

function nextSlide(pub) {
  const cur = carouselIdx.value[pub.id] || 0
  if (cur < pub.media_attachments.length - 1)
    carouselIdx.value = { ...carouselIdx.value, [pub.id]: cur + 1 }
}

// ── Filter: only posts ────────────────────────────────────────────────────
const isPost = (p) => !p.tipo_publicacion || p.tipo_publicacion === 'post'
const postsPublicadas  = computed(() => store.publicaciones.filter(isPost))
const postsBorradores  = computed(() => store.borradores.filter(isPost))
const postsProgramadas = computed(() => store.programadas.filter(isPost))

// ── Tabs: Borradores → Programadas → Publicadas ───────────────────────────
const tabActual = computed(() => route.query.tab || 'borradores')

const tabs = computed(() => [
  { key: 'borradores',  label: '📝 Borradores',  count: postsBorradores.value.length },
  { key: 'programadas', label: '📅 Programadas', count: postsProgramadas.value.length },
  { key: 'publicadas',  label: '✅ Publicadas',  count: postsPublicadas.value.length },
])

function cambiarTab(key) {
  router.push({ query: { tab: key } })
}

// ── Load data on tab change ────────────────────────────────────────────────
function cargarTab(tab) {
  if (tab === 'publicadas')  store.cargarPublicaciones()
  if (tab === 'borradores')  store.cargarBorradores()
  if (tab === 'programadas') store.cargarProgramadas()
}

watch(tabActual, (tab) => {
  cargarTab(tab)
  if (tab === 'borradores') {
    setTimeout(() => store.cargarBorradores(true), 1500)
  }
}, { immediate: true })

onMounted(() => {
  productosStore.cargarProductos()
  notificacionesStore.$subscribe((mutation, state) => {
    const last = state.notificaciones?.[0]
    if (last?.tipo === 'contenido_listo_revision') {
      store.cargarProgramadas()
      mostrarToast('🎨 Nueva publicación lista para revisar')
    }
  })
})

// ── Actions ────────────────────────────────────────────────────────────────
function onCreada(pub) {
  mostrarToast('✅ Post creado en Borradores')
  if (tabActual.value !== 'borradores') cambiarTab('borradores')
}

function abrirEditar(pub, tab) {
  pubEditando.value = pub
  tabEdicion.value  = tab
}

function onGuardado() {
  mostrarToast('✅ Publicación guardada')
}

const pubPublicando   = ref(null)
const modalPublicando = ref(null)

async function publicarYa(pub) {
  pubPublicando.value = pub
  await nextTick()
  try {
    const data = await store.publicarAhora(pub.id)
    modalPublicando.value?.completar(data)
  } catch (e) {
    const msg = e?.response?.data?.detail || 'Error publicando'
    modalPublicando.value?.fallar(msg)
  }
}

function onPublicadoExito() {
  pubPublicando.value = null
  store.cargarPublicaciones()
  mostrarToast('🚀 Post publicado exitosamente')
}

async function eliminar(pub) {
  if (!confirm('¿Eliminar esta publicación?')) return
  try {
    await store.eliminarPublicacion(pub.id)
    mostrarToast('🗑️ Publicación eliminada')
  } catch (e) {
    mostrarToast('❌ Error eliminando', 'error')
  }
}

// ── Toast ──────────────────────────────────────────────────────────────────
let toastTimer = null
function mostrarToast(msg, tipo = 'ok') {
  toast.value = { msg, tipo }
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = null }, 3500)
}

// ── Formatters ─────────────────────────────────────────────────────────────
function formatFecha(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString('es-CO', { day: '2-digit', month: 'short', year: 'numeric' })
}
function formatFechaCompleta(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleString('es-CO', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}
</script>

<style scoped>
.toast-enter-active, .toast-leave-active { transition: all 0.3s ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-12px); }
.btn-icon { color: rgb(107 114 128); font-size: 0.875rem; padding: 0.25rem 0.5rem; border-radius: 0.5rem; transition: color 0.15s; }
.line-clamp-2 { display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden; }
.line-clamp-3 { display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden; }

/* ── Carousel ── */
.carousel-track {
  display: flex;
  width: 100%;
  transition: transform 0.35s cubic-bezier(0.4, 0, 0.2, 1);
}
.carousel-slide {
  flex-shrink: 0;
  width: 100%;
  height: 100%;
}
.carousel-arrow {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: rgba(0,0,0,0.55);
  color: white;
  font-size: 1.25rem;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: background 0.15s;
  z-index: 10;
  border: none;
  padding: 0;
}
.carousel-arrow:hover { background: rgba(0,0,0,0.8); }
</style>
