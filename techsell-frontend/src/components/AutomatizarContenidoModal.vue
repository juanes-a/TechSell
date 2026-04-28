<template>
  <Transition name="modal">
    <div v-if="modelValue" class="modal-overlay" @click.self="cerrar">
      <div class="modal-container">
        <!-- Header -->
        <div class="modal-header">
          <h2 class="text-xl font-bold text-white">✨ Automatizar Contenido</h2>
          <button @click="cerrar" class="text-gray-400 hover:text-white transition-colors text-2xl leading-none">
            ×
          </button>
        </div>

        <!-- Tabs -->
        <div class="modal-tabs">
          <button @click="tabActivo = 'manual'"
            :class="['tab-button', { active: tabActivo === 'manual' }]">
            📸 Publicación Manual
          </button>
          <button @click="tabActivo = 'piloto'"
            :class="['tab-button', { active: tabActivo === 'piloto' }]">
            🤖 Piloto Automático
          </button>
        </div>

        <!-- Step Indicator (Manual only) -->
        <div v-if="tabActivo === 'manual'" class="step-indicator">
          <div v-for="(step, idx) in steps" :key="idx"
            :class="['step-item', { active: pasoActual === idx + 1, completed: pasoActual > idx + 1 }]">
            <div class="step-circle">{{ idx + 1 }}</div>
            <span class="step-label">{{ step }}</span>
          </div>
          <div class="step-progress-bar">
            <div class="step-progress-fill" :style="{ width: `${((pasoActual - 1) / 2) * 100}%` }"></div>
          </div>
        </div>

        <!-- Content -->
        <div class="modal-body">
          <!-- ═══════════════════════════════════════ -->
          <!-- MANUAL TAB -->
          <!-- ═══════════════════════════════════════ -->
          <div v-if="tabActivo === 'manual'">
            <!-- STEP 1: Imagen Base -->
            <div v-if="pasoActual === 1" class="step-content">
            <h3 class="text-lg font-semibold text-white mb-4">📸 Selecciona la imagen base</h3>
            <p class="text-gray-400 text-sm mb-4">
              Producto: <span class="text-white font-medium">{{ producto?.nombre }}</span>
            </p>

            <!-- Photo Grid -->
            <div v-if="producto?.fotos && producto.fotos.length > 0" class="photo-grid">
              <div v-for="foto in producto.fotos" :key="foto.id"
                @click="seleccionarFoto(foto.url_cloudinary)"
                :class="['photo-card', { selected: form.imagenBaseUrl === foto.url_cloudinary }]">
                <img :src="foto.url_cloudinary" :alt="producto.nombre" class="photo-img" />
                <div v-if="form.imagenBaseUrl === foto.url_cloudinary" class="photo-check">✓</div>
              </div>
            </div>

            <p v-else class="text-gray-500 text-sm mb-4">
              Este producto no tiene fotos. Sube una a continuación.
            </p>

            <!-- Upload Option -->
            <div class="mt-4">
              <label class="upload-label">
                <input type="file" accept="image/*" @change="subirOtraFoto" class="hidden" />
                <span class="upload-button">📎 Usar otra foto</span>
              </label>
            </div>

            <!-- Custom Image Preview -->
            <div v-if="form.imagenBaseUrl && !producto?.fotos?.find(f => f.url_cloudinary === form.imagenBaseUrl)"
              class="mt-4 photo-preview">
              <img :src="form.imagenBaseUrl" alt="Imagen personalizada" class="preview-img" />
            </div>
          </div>

          <!-- STEP 2: Configurar Contenido -->
          <div v-else-if="pasoActual === 2" class="step-content">
            <h3 class="text-lg font-semibold text-white mb-4">⚙️ Configurar contenido</h3>

            <!-- Seleccionador de tipo de publicación -->
            <div class="tipo-publicacion-grid">
              <div @click="seleccionarTipoPublicacion('post')"
                :class="['tipo-pub-card', { selected: form.tipoPublicacion === 'post' }]">
                <span class="tipo-pub-icon">📸</span>
                <span class="tipo-pub-nombre">Post</span>
                <span class="tipo-pub-desc">Imagen fija permanente</span>
              </div>
              <div @click="seleccionarTipoPublicacion('reel')"
                :class="['tipo-pub-card', { selected: form.tipoPublicacion === 'reel' }]">
                <span class="tipo-pub-icon">🎬</span>
                <span class="tipo-pub-nombre">Reel</span>
                <span class="tipo-pub-desc">Video en tu perfil</span>
              </div>
              <div @click="seleccionarTipoPublicacion('story')"
                :class="['tipo-pub-card', { selected: form.tipoPublicacion === 'story' }]">
                <span class="tipo-pub-icon">⏱️</span>
                <span class="tipo-pub-nombre">Story</span>
                <span class="tipo-pub-desc">Imagen o video 24h</span>
              </div>
            </div>

            <!-- Story: selector imagen / video -->
            <div v-if="form.tipoPublicacion === 'story'" class="mt-4">
              <label class="label mb-2">Tipo de Story</label>
              <div class="tipo-toggle">
                <button @click="form.tipo = 'imagen'"
                  :class="['tipo-btn', { active: form.tipo === 'imagen' }]">
                  🖼️ Imagen
                </button>
                <button @click="form.tipo = 'video'"
                  :class="['tipo-btn', { active: form.tipo === 'video' }]">
                  🎬 Video
                </button>
              </div>
              <p class="text-xs text-gray-500 mt-2">
                📐 Formato 9:16 — se generará en vertical para Stories
              </p>
            </div>

            <!-- Modo Selector -->
            <div class="mt-6">
              <label class="label">Modo de generación</label>
              <div class="modo-grid">
                <div v-for="modo in modos" :key="modo.value"
                  @click="cambiarModo(modo.value)"
                  :class="['modo-card', { selected: form.modo === modo.value }]">
                  <span class="modo-icon">{{ modo.icon }}</span>
                  <div class="modo-info">
                    <span class="modo-name">{{ modo.label }}</span>
                    <span class="modo-description">{{ modo.description }}</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Duración (Video only) -->
            <div v-if="form.tipo === 'video'" class="mt-6">
              <label class="label">Duración</label>
              <div class="duracion-buttons">
                <button @click="form.duracionVideo = 5"
                  :class="['duration-btn', { active: form.duracionVideo === 5 }]">
                  5 segundos
                </button>
                <button @click="form.duracionVideo = 10"
                  :class="['duration-btn', { active: form.duracionVideo === 10 }]">
                  10 segundos
                </button>
              </div>
            </div>

            <!-- Prompt Mode Toggle -->
            <div class="mt-6">
              <label class="label mb-3">¿Cómo quieres escribir el prompt?</label>
              <div class="prompt-mode-toggle">
                <button @click="modoPrompt = 'ai'"
                  :class="['toggle-option', { active: modoPrompt === 'ai' }]">
                  <span class="toggle-icon">🤖</span>
                  <span class="toggle-text">Generar con IA</span>
                </button>
                <button @click="modoPrompt = 'manual'"
                  :class="['toggle-option', { active: modoPrompt === 'manual' }]">
                  <span class="toggle-icon">✏️</span>
                  <span class="toggle-text">Escribir yo mismo</span>
                </button>
              </div>
            </div>

            <!-- AI Mode: Idea → Prompt -->
            <div v-if="modoPrompt === 'ai'" class="mt-6 prompt-section">
              <label class="label">¿Qué quieres transmitir? Descríbelo en tus palabras</label>
              <textarea v-model="form.ideaUsuario" rows="4"
                placeholder="Ej: Quiero mostrar a alguien joven y feliz usando este portátil, ambiente gaming con luces de colores..."
                class="textarea"></textarea>

              <button @click="generarPromptIA" :disabled="!form.ideaUsuario || store.generandoPrompt"
                class="btn-generate-prompt">
                {{ store.generandoPrompt ? '⏳ Optimizando...' : '🤖 Generar prompt con IA' }}
              </button>

              <!-- Generated Prompt Display -->
              <div v-if="form.promptGenerado" class="mt-4 prompt-display">
                <div class="flex items-center justify-between mb-2">
                  <span class="text-sm text-gray-400">Prompt optimizado:</span>
                  <button @click="editandoPrompt = !editandoPrompt" class="text-sm text-purple-400 hover:text-purple-300">
                    {{ editandoPrompt ? '💾 Guardar' : '✏️ Editar' }}
                  </button>
                </div>
                <textarea v-if="editandoPrompt" v-model="form.promptGenerado" rows="4"
                  class="textarea"></textarea>
                <div v-else class="prompt-box">
                  {{ form.promptGenerado }}
                </div>
              </div>
            </div>

            <!-- Manual Mode: Direct Prompt -->
            <div v-else class="mt-6 prompt-section">
              <label class="label">Tu prompt directo</label>
              <textarea v-model="form.promptGenerado" rows="6"
                placeholder="Escribe aquí exactamente lo que quieres que Grok genere... Ej: A modern gaming laptop on a desk with RGB lighting, vibrant neon colors, cinematic composition, 4K quality"
                class="textarea"></textarea>
              <p class="text-xs text-gray-500 mt-2">
                💡 Tip: Escribe en inglés para mejores resultados con Grok
              </p>
            </div>

            <!-- Generate Button -->
            <div class="mt-6">
              <button @click="generarContenido" :disabled="!puedeGenerar || generando"
                class="btn-primary w-full">
                {{ generando ? (form.tipo === 'imagen' ? '⏳ Creando imagen...' : '⏳ Generando video...') : '✨ Generar contenido' }}
              </button>
            </div>

            <!-- Generation Progress -->
            <div v-if="generando" class="mt-4 generation-progress">
              <div class="spinner"></div>
              <p class="text-gray-300 text-sm mt-2">
                {{ form.tipo === 'imagen' ? 'Grok está creando tu imagen... (30-60 seg)' : 'Generando video... (1-2 min)' }}
              </p>
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: `${progreso}%` }"></div>
              </div>
            </div>

            <!-- Result Preview -->
            <Transition name="fade">
              <div v-if="resultadoUrl" class="mt-6 result-preview">
                <h4 class="text-white font-semibold mb-3">¡Contenido generado! 🎉</h4>
                <img v-if="form.tipo === 'imagen'" :src="resultadoUrl" alt="Resultado" class="result-img" />
                <video v-else :src="resultadoUrl" controls class="result-video"></video>

                <div class="result-actions">
                  <button @click="regenerar" class="btn-secondary">
                    🔄 Regenerar
                  </button>
                  <button @click="avanzarPaso" class="btn-primary">
                    ✅ Usar este
                  </button>
                </div>
              </div>
            </Transition>
          </div>

          <!-- STEP 3: Programar Publicación -->
          <div v-else-if="pasoActual === 3" class="step-content">
            <h3 class="text-lg font-semibold text-white mb-4">📅 Programar publicación</h3>

            <!-- Result Thumbnail -->
            <div v-if="resultadoUrl" class="result-thumb">
              <img v-if="form.tipo === 'imagen'" :src="resultadoUrl" alt="Preview" />
              <video v-else :src="resultadoUrl" muted></video>
            </div>

            <!-- Publish Mode Options -->
            <div class="publish-mode-options mt-6">
              <div @click="modoPublicacion = 'ahora'"
                :class="['publish-option-card', { selected: modoPublicacion === 'ahora' }]">
                <div class="option-icon">⚡</div>
                <div class="option-content">
                  <h4 class="option-title">Publicar ahora</h4>
                  <p class="option-desc">Sube ya mismo</p>
                </div>
              </div>

              <div @click="modoPublicacion = 'programar'"
                :class="['publish-option-card', { selected: modoPublicacion === 'programar' }]">
                <div class="option-icon">📅</div>
                <div class="option-content">
                  <h4 class="option-title">Programar</h4>
                  <p class="option-desc">Elige día y hora</p>
                </div>
              </div>
            </div>

            <!-- Days Selector (only for programar mode) -->
            <div v-if="modoPublicacion === 'programar'" class="mt-6">
              <label class="label">Días de publicación</label>
              <div class="days-grid">
                <button v-for="dia in diasSemana" :key="dia.value"
                  @click="toggleDia(dia.value)"
                  :class="['day-btn', { active: form.diasSeleccionados.includes(dia.value) }]">
                  {{ dia.short }}
                </button>
              </div>
            </div>

            <!-- Time Picker (only for programar mode) -->
            <div v-if="modoPublicacion === 'programar'" class="mt-6">
              <label class="label">Hora de publicación</label>
              <select v-model="form.horaPublicacion" class="select">
                <option v-for="hora in horasDisponibles" :key="hora" :value="hora">{{ hora }}</option>
              </select>
            </div>

            <!-- Platform Selector -->
            <div class="mt-6">
              <label class="label">Plataformas</label>
              <div class="platform-grid">
                <div @click="togglePlataforma('facebook')"
                  :class="['platform-card', { selected: form.plataformasSeleccionadas.includes('facebook') }]">
                  📘 Facebook
                </div>
                <div @click="togglePlataforma('instagram')"
                  :class="['platform-card', { selected: form.plataformasSeleccionadas.includes('instagram') }]">
                  📷 Instagram
                </div>
                <div @click="seleccionarAmbasPlataformas"
                  :class="['platform-card', { selected: form.plataformasSeleccionadas.length === 2 }]">
                  🌐 Ambas
                </div>
              </div>
            </div>

            <!-- Auto-publish Toggle (only for programar mode) -->
            <div v-if="modoPublicacion === 'programar'" class="mt-6">
              <label class="flex items-center cursor-pointer">
                <input type="checkbox" v-model="form.autoPublicar" class="toggle-checkbox" />
                <span class="ml-3 text-gray-300">Publicar automáticamente sin revisión</span>
              </label>
              <p v-if="form.autoPublicar" class="text-orange-400 text-xs mt-2">
                ⚠️ El contenido se publicará sin que lo revises
              </p>
            </div>

            <!-- Action Button -->
            <div class="mt-8">
              <button @click="modoPublicacion === 'ahora' ? publicarAhora() : programar()"
                :disabled="(modoPublicacion === 'programar' && !puedeProgramar) || programando"
                class="btn-primary w-full">
                {{ programando ? '⏳ Procesando...' : (modoPublicacion === 'ahora' ? '🚀 Publicar ahora' : '📅 Programar') }}
              </button>
            </div>

            <!-- Success Message -->
            <Transition name="fade">
              <div v-if="programado" class="mt-6 success-message">
                <div class="confetti">🎉</div>
                <p class="text-white font-semibold">¡Contenido programado!</p>
                <p class="text-gray-400 text-sm">Se publicará según tu configuración</p>
              </div>
            </Transition>
          </div>
          </div> <!-- End Manual Tab -->

          <!-- ═══════════════════════════════════════ -->
          <!-- PILOTO AUTOMÁTICO TAB -->
          <!-- ═══════════════════════════════════════ -->
          <div v-else-if="tabActivo === 'piloto'" class="piloto-tab">
            <div class="piloto-header">
              <h3 class="text-lg font-semibold text-white mb-2">{{ producto?.nombre }}</h3>
              <img v-if="producto?.foto_principal" :src="producto.foto_principal"
                alt="Producto" class="piloto-product-img" />
            </div>

            <!-- PILOTO STEP 1: Configurar semanas -->
            <div v-if="pilotoStep === 1" class="piloto-step">
              <h4 class="piloto-step-title">¿Cuántas semanas quieres automatizar?</h4>
              <input type="number" v-model.number="pilotoForm.semanas" min="1" max="12"
                class="piloto-number-input" />
              <p class="piloto-helper">Se generarán publicaciones durante {{ pilotoForm.semanas }} semanas</p>
              <button @click="pilotoStep = 2" class="btn-primary mt-6">
                Siguiente →
              </button>
            </div>

            <!-- PILOTO STEP 2: Configurar días y horas -->
            <div v-else-if="pilotoStep === 2" class="piloto-step">
              <h4 class="piloto-step-title">¿Qué días y cuántas publicaciones por día?</h4>

              <div class="dias-buttons">
                <button v-for="dia in diasSemana" :key="dia.value"
                  @click="toggleDiaPiloto(dia.value)"
                  :class="['dia-btn', { active: pilotoForm.diasActivos[dia.value] }]">
                  {{ dia.short }}
                </button>
              </div>

              <!-- Config for each active day -->
              <div v-for="(config, dia) in pilotoForm.diasActivos" :key="dia" class="dia-config-card">
                <h5 class="dia-config-title">{{ capitalize(dia) }}</h5>

                <label class="label text-sm">Número de publicaciones:</label>
                <div class="slot-count-buttons">
                  <button v-for="n in [1, 2, 3]" :key="n"
                    @click="config.slots = n; updateSlotHoras(dia, n)"
                    :class="['slot-btn', { active: config.slots === n }]">
                    {{ n }}
                  </button>
                </div>

                <div v-for="(hora, idx) in config.horas" :key="idx" class="hora-selector">
                  <label class="label text-sm">Slot {{ idx + 1 }} - Hora:</label>
                  <select v-model="config.horas[idx]" class="hora-select">
                    <option v-for="h in horasDisponibles" :key="h" :value="h">{{ h }}</option>
                  </select>
                </div>
              </div>

              <div v-if="Object.keys(pilotoForm.diasActivos).length > 0" class="piloto-summary-box">
                <p class="text-white font-semibold">Total: {{ totalSlotsPorSemana }} publicaciones/semana</p>
                <p class="text-gray-400 text-sm">× {{ pilotoForm.semanas }} semanas = {{ totalPublicaciones }} publicaciones</p>
              </div>

              <div class="flex gap-3 mt-6">
                <button @click="pilotoStep = 1" class="btn-secondary">← Atrás</button>
                <button @click="generarSlotConfigs" :disabled="totalSlotsPorSemana === 0"
                  class="btn-primary flex-1">
                  Siguiente →
                </button>
              </div>
            </div>

            <!-- PILOTO STEP 3: Configurar cada slot -->
            <div v-else-if="pilotoStep === 3" class="piloto-step">
              <h4 class="piloto-step-title">Configurar cada slot</h4>

              <div class="slot-configs-grid">
                <div v-for="(slot, idx) in pilotoForm.slotConfigs" :key="idx" class="slot-config-card">
                  <div class="slot-config-header">
                    <span class="slot-day">{{ capitalize(slot.dia) }}</span>
                    <span class="slot-time">{{ slot.hora }}</span>
                  </div>

                  <div class="slot-config-row">
                    <label class="label text-xs">Modo:</label>
                    <select v-model="slot.modo" class="config-select">
                      <option value="llamativo">✨ Llamativo</option>
                      <option value="informativo">📋 Informativo</option>
                      <option value="lifestyle">🌅 Lifestyle</option>
                      <option value="conceptual">🎭 Conceptual</option>
                    </select>
                  </div>

                  <div class="slot-config-row">
                    <label class="label text-xs">Tipo:</label>
                    <div class="tipo-toggle">
                      <button @click="slot.tipoPublicacion = 'post'; slot.tipo = 'imagen'; slot.formato = 'post'"
                        :class="['tipo-btn', { active: slot.tipoPublicacion === 'post' }]">
                        📸 Post
                      </button>
                      <button @click="slot.tipoPublicacion = 'reel'; slot.tipo = 'video'; slot.formato = 'post'"
                        :class="['tipo-btn', { active: slot.tipoPublicacion === 'reel' }]">
                        🎬 Reel
                      </button>
                      <button @click="slot.tipoPublicacion = 'story'; slot.tipo = 'video'; slot.formato = 'story'"
                        :class="['tipo-btn', { active: slot.tipoPublicacion === 'story' }]">
                        ⏱️ Story
                      </button>
                    </div>
                  </div>

                  <div class="slot-config-row">
                    <label class="label text-xs">Plataforma:</label>
                    <div class="platform-buttons">
                      <button @click="toggleSlotPlatform(slot, 'facebook')"
                        :class="['platform-btn', { active: slot.plataformas.includes('facebook') }]">
                        FB
                      </button>
                      <button @click="toggleSlotPlatform(slot, 'instagram')"
                        :class="['platform-btn', { active: slot.plataformas.includes('instagram') }]">
                        IG
                      </button>
                      <button @click="slot.plataformas = ['facebook', 'instagram']"
                        :class="['platform-btn ambas', { active: slot.plataformas.length === 2 }]">
                        Ambas
                      </button>
                    </div>
                  </div>
                </div>
              </div>

              <button @click="aplicarConfigATodos" class="btn-secondary w-full mt-4">
                📋 Aplicar config del primer slot a todos
              </button>

              <div class="flex gap-3 mt-6">
                <button @click="pilotoStep = 2" class="btn-secondary">← Atrás</button>
                <button @click="pilotoStep = 4" class="btn-primary flex-1">
                  Siguiente →
                </button>
              </div>
            </div>

            <!-- PILOTO STEP 4: Revisión y publicación -->
            <div v-else-if="pilotoStep === 4" class="piloto-step">
              <h4 class="piloto-step-title">¿Cómo quieres manejar cada publicación?</h4>

              <div class="revision-options">
                <div @click="pilotoForm.modoRevision = 'revisar'"
                  :class="['revision-card', { selected: pilotoForm.modoRevision === 'revisar' }]">
                  <div class="revision-icon">✅</div>
                  <h5 class="revision-title">Revisar antes de publicar</h5>
                  <p class="revision-desc">
                    Grok genera la imagen 3 horas antes. Te notificamos para que la apruebes o rechaces.
                  </p>
                </div>

                <div @click="pilotoForm.modoRevision = 'automatico'"
                  :class="['revision-card', { selected: pilotoForm.modoRevision === 'automatico' }]">
                  <div class="revision-icon">🤖</div>
                  <h5 class="revision-title">Publicación automática</h5>
                  <p class="revision-desc">
                    Grok genera y publica sin intervención. Funciona solo.
                    <span class="text-yellow-400">⚠️ Sin revisión previa</span>
                  </p>
                </div>
              </div>

              <!-- Summary -->
              <div class="piloto-summary-card">
                <h5 class="text-lg font-bold text-white mb-3">📊 Resumen de tu automatización</h5>
                <div class="summary-row">
                  <span class="summary-label">Producto:</span>
                  <span class="summary-value">{{ producto?.nombre }}</span>
                </div>
                <div class="summary-row">
                  <span class="summary-label">Duración:</span>
                  <span class="summary-value">{{ pilotoForm.semanas }} semanas</span>
                </div>
                <div class="summary-row">
                  <span class="summary-label">Publicaciones:</span>
                  <span class="summary-value">{{ totalPublicaciones }} en total</span>
                </div>
                <div class="summary-row">
                  <span class="summary-label">Próxima generación:</span>
                  <span class="summary-value">{{ proximaGeneracion }}</span>
                </div>
                <div class="summary-row">
                  <span class="summary-label">Costo estimado:</span>
                  <span class="summary-value">${ costoEstimado.toFixed(2) } USD</span>
                </div>
              </div>

              <div class="flex gap-3 mt-6">
                <button @click="pilotoStep = 3" class="btn-secondary">← Atrás</button>
                <button @click="activarPiloto" :disabled="pilotoStore.activando"
                  class="btn-primary-large flex-1">
                  {{ pilotoStore.activando ? '⏳ Activando...' : '🚀 Activar Piloto Automático' }}
                </button>
              </div>
            </div>

            <!-- Success state -->
            <div v-else-if="pilotoStep === 5" class="piloto-success">
              <div class="success-icon">✅</div>
              <h3 class="text-xl font-bold text-white mb-2">¡Piloto Automático Activado!</h3>
              <p class="text-gray-300 mb-4">
                Tu piloto está programado y comenzará a generar contenido según tu configuración.
              </p>
              <button @click="cerrar" class="btn-primary">
                Cerrar
              </button>
            </div>
          </div>

        </div>

        <!-- Footer (Manual tab only) -->
        <div v-if="tabActivo === 'manual'" class="modal-footer">
          <button v-if="pasoActual > 1 && !resultadoUrl" @click="retrocederPaso" class="btn-secondary">
            ← Atrás
          </button>
          <button v-if="pasoActual === 1" @click="avanzarPaso" :disabled="!form.imagenBaseUrl"
            class="btn-primary ml-auto">
            Siguiente →
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useContenidoAutomaticoStore } from '../stores/contenidoAutomatico'
import { usePilotoAutomaticoStore } from '../stores/pilotoAutomatico'
import { useProductosStore } from '../stores/productos'
import { usePublicacionesStore } from '../stores/publicaciones'
import api from '../api/index'

const props = defineProps({
  modelValue: Boolean,
  producto: Object,
})

const emit = defineEmits(['update:modelValue'])

const router         = useRouter()
const store          = useContenidoAutomaticoStore()
const pilotoStore    = usePilotoAutomaticoStore()
const productosStore = useProductosStore()
const pubStore       = usePublicacionesStore()

// Tab state
const tabActivo = ref('manual') // 'manual' or 'piloto'

// Manual tab state
const steps = ['Imagen base', 'Configurar', 'Programar']
const pasoActual = ref(1)
const editandoPrompt = ref(false)
const modoPrompt = ref('ai') // 'ai' or 'manual'
const generando = ref(false)
const programando = ref(false)
const programado = ref(false)
const modoPublicacion = ref('ahora') // 'ahora' or 'programar'
const resultadoUrl = ref(null)
const contenidoId = ref(null)
const progreso = ref(0)

// Piloto tab state
const pilotoForm = ref({
  semanas: 4,
  diasActivos: {}, // { 'viernes': { slots: 2, horas: ['12:00', '18:00'] } }
  slotConfigs: [], // Array of slot configurations
  modoRevision: 'revisar', // 'revisar' or 'automatico'
})
const pilotoStep = ref(1) // 1: semanas, 2: días/horas, 3: config slots, 4: revisión
const activandoPiloto = ref(false)
const pilotoResumen = ref(null)

const form = ref({
  imagenBaseUrl: '',
  ideaUsuario: '',
  promptGenerado: '',
  tipoPublicacion: 'post',
  tipo: 'imagen',
  formato: 'post',
  modo: 'llamativo',
  duracionVideo: 5,
  diasSeleccionados: [],
  horaPublicacion: '18:00',
  plataformasSeleccionadas: ['facebook'],
  autoPublicar: false,
})

const modos = [
  {
    value: 'llamativo',
    label: 'Llamativo',
    icon: '✨',
    description: 'Contenido viral y explosivo'
  },
  {
    value: 'informativo',
    label: 'Informativo',
    icon: '📋',
    description: 'Specs claras y profesionales'
  },
  {
    value: 'lifestyle',
    label: 'Lifestyle',
    icon: '🌅',
    description: 'Personas usando el producto'
  },
  {
    value: 'conceptual',
    label: 'Conceptual',
    icon: '🎭',
    description: 'Artístico y metafórico'
  },
]

const diasSemana = [
  { value: 'lunes', short: 'L' },
  { value: 'martes', short: 'M' },
  { value: 'miercoles', short: 'X' },
  { value: 'jueves', short: 'J' },
  { value: 'viernes', short: 'V' },
  { value: 'sabado', short: 'S' },
  { value: 'domingo', short: 'D' },
]

const horasDisponibles = computed(() => {
  const horas = []
  for (let h = 6; h <= 23; h++) {
    for (let m of [0, 30]) {
      const hora = `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}`
      horas.push(hora)
    }
  }
  return horas
})

const puedeGenerar = computed(() => {
  return form.value.promptGenerado && form.value.imagenBaseUrl
})

const puedeProgramar = computed(() => {
  return form.value.diasSeleccionados.length > 0 && form.value.plataformasSeleccionadas.length > 0
})

function seleccionarFoto(url) {
  form.value.imagenBaseUrl = url
}

async function subirOtraFoto(event) {
  const file = event.target.files[0]
  if (!file) return

  try {
    const formData = new FormData()
    formData.append('archivo', file)
    formData.append('es_principal', false)

    const res = await api.post(`/productos/${props.producto.id}/fotos`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })

    form.value.imagenBaseUrl = res.data.url_cloudinary
    // Reload product photos
    await productosStore.cargarProductos()
  } catch (e) {
    console.error('Error subiendo foto:', e)
    alert('Error al subir la foto')
  }
}

async function generarPromptIA() {
  if (!form.value.ideaUsuario) return

  try {
    const prompt = await store.generarPrompt(
      form.value.ideaUsuario,
      props.producto.id,
      form.value.modo
    )
    form.value.promptGenerado = prompt
  } catch (e) {
    alert('Error generando prompt: ' + (e.response?.data?.detail || e.message))
  }
}

function cambiarModo(nuevoModo) {
  form.value.modo = nuevoModo
  // Auto-regenerate prompt if idea is already filled
  if (form.value.ideaUsuario && form.value.promptGenerado) {
    generarPromptIA()
  }
}

function seleccionarTipoPublicacion(tipo) {
  form.value.tipoPublicacion = tipo
  if (tipo === 'post') {
    form.value.tipo = 'imagen'
    form.value.formato = 'post'
  } else if (tipo === 'reel') {
    form.value.tipo = 'video'
    form.value.formato = 'post'
  } else if (tipo === 'story') {
    // No forzar tipo — el usuario elige imagen o video via el selector
    // Solo resetear a 'imagen' si venía de reel (que fuerza video)
    if (form.value.formato !== 'story') {
      form.value.tipo = 'imagen'
    }
    form.value.formato = 'story'
  }
}

async function generarContenido() {
  if (!puedeGenerar.value) return

  generando.value = true
  progreso.value = 0

  // Simulate progress
  const progressInterval = setInterval(() => {
    if (progreso.value < 90) {
      progreso.value += Math.random() * 10
    }
  }, 2000)

  try {
    const data = {
      producto_id: props.producto.id,
      imagen_base_url: form.value.imagenBaseUrl,
      idea_usuario: form.value.ideaUsuario,
      prompt_generado: form.value.promptGenerado,
      tipo: form.value.tipo,
      formato: form.value.formato,
      tipo_publicacion: form.value.tipoPublicacion,
      modo: form.value.modo,
      duracion_video: form.value.tipo === 'video' ? form.value.duracionVideo : null,
      dias_semana: JSON.stringify([]),
      hora_publicacion: '18:00',
      plataformas: JSON.stringify([]),
      auto_publicar: false,
    }

    console.log('📤 Frontend sending to /generar:', JSON.stringify(data, null, 2))

    const contenido = await store.generarContenido(data)
    contenidoId.value = contenido.id

    // Start polling
    store.pollEstado(contenido.id, (estado) => {
      if (estado.estado === 'listo') {
        resultadoUrl.value = estado.resultado_url
        progreso.value = 100
        clearInterval(progressInterval)
        generando.value = false
      } else if (estado.estado === 'error') {
        alert('Error: ' + estado.error_mensaje)
        progreso.value = 0
        clearInterval(progressInterval)
        generando.value = false
      }
    })
  } catch (e) {
    console.error('Error:', e)
    alert('Error generando contenido: ' + (e.response?.data?.detail || e.message))
    clearInterval(progressInterval)
    generando.value = false
    progreso.value = 0
  }
}

function regenerar() {
  resultadoUrl.value = null
  progreso.value = 0
  generarContenido()
}

function toggleDia(dia) {
  const idx = form.value.diasSeleccionados.indexOf(dia)
  if (idx > -1) {
    form.value.diasSeleccionados.splice(idx, 1)
  } else {
    form.value.diasSeleccionados.push(dia)
  }
}

function togglePlataforma(plataforma) {
  const idx = form.value.plataformasSeleccionadas.indexOf(plataforma)
  if (idx > -1) {
    form.value.plataformasSeleccionadas.splice(idx, 1)
  } else {
    form.value.plataformasSeleccionadas.push(plataforma)
  }
}

function seleccionarAmbasPlataformas() {
  if (form.value.plataformasSeleccionadas.length === 2) {
    form.value.plataformasSeleccionadas = []
  } else {
    form.value.plataformasSeleccionadas = ['facebook', 'instagram']
  }
}

async function publicarAhora() {
  if (!contenidoId.value) return
  programando.value = true
  try {
    const plataforma = form.value.plataformasSeleccionadas.length === 2
      ? 'ambas'
      : (form.value.plataformasSeleccionadas[0] || 'facebook')

    // Solo crear borradores, NO publicar inmediatamente
    const pubs = await pubStore.crearDesdeContenido(
      contenidoId.value,
      plataforma,
      null,
      false,
    )

    programado.value = true
    setTimeout(() => {
      cerrar()
      if (form.value.tipoPublicacion === 'story') {
        router.push('/negocio/stories')
      } else {
        router.push('/negocio/publicaciones?tab=borradores')
      }
    }, 1500)
  } catch (e) {
    console.error('Error creando borrador:', e)
    alert('Error al crear borrador: ' + (e.response?.data?.detail || e.message))
  } finally {
    programando.value = false
  }
}

async function programar() {
  if (!puedeProgramar.value || !contenidoId.value) return
  programando.value = true
  try {
    // Build publicar_en datetime from selected day + hour
    const dia = form.value.diasSeleccionados[0]
    const hora = form.value.horaPublicacion
    const diasMap = { lunes: 1, martes: 2, miercoles: 3, jueves: 4, viernes: 5, sabado: 6, domingo: 0 }
    const ahora = new Date()
    const targetDay = diasMap[dia] ?? 0
    let daysAhead = targetDay - ahora.getDay()
    if (daysAhead <= 0) daysAhead += 7
    const publicarEn = new Date(ahora)
    publicarEn.setDate(ahora.getDate() + daysAhead)
    const [hh, mm] = hora.split(':')
    publicarEn.setHours(parseInt(hh), parseInt(mm), 0, 0)

    const plataforma = form.value.plataformasSeleccionadas.length === 2
      ? 'ambas'
      : (form.value.plataformasSeleccionadas[0] || 'facebook')

    await pubStore.crearDesdeContenido(
      contenidoId.value,
      plataforma,
      publicarEn.toISOString(),
      form.value.autoPublicar,
    )

    programado.value = true
    setTimeout(() => {
      cerrar()
      if (form.value.tipoPublicacion === 'story') {
        router.push('/negocio/stories')
      } else {
        router.push('/negocio/publicaciones?tab=programadas')
      }
    }, 1500)
  } catch (e) {
    console.error('Error programando:', e)
    alert('Error al programar: ' + (e.response?.data?.detail || e.message))
  } finally {
    programando.value = false
  }
}

function avanzarPaso() {
  if (pasoActual.value < 3) {
    pasoActual.value++
  }
}

function retrocederPaso() {
  if (pasoActual.value > 1) {
    pasoActual.value--
  }
}

// ═══════════════════════════════════════
// PILOTO FUNCTIONS
// ═══════════════════════════════════════

function toggleDiaPiloto(dia) {
  if (pilotoForm.value.diasActivos[dia]) {
    delete pilotoForm.value.diasActivos[dia]
  } else {
    pilotoForm.value.diasActivos[dia] = {
      slots: 1,
      horas: ['12:00']
    }
  }
}

function updateSlotHoras(dia, numSlots) {
  const config = pilotoForm.value.diasActivos[dia]
  if (!config) return

  const currentHoras = config.horas
  if (numSlots > currentHoras.length) {
    // Add more hours
    while (config.horas.length < numSlots) {
      config.horas.push('18:00')
    }
  } else {
    // Remove extra hours
    config.horas = config.horas.slice(0, numSlots)
  }
}

function generarSlotConfigs() {
  pilotoForm.value.slotConfigs = []

  for (const [dia, config] of Object.entries(pilotoForm.value.diasActivos)) {
    for (let i = 0; i < config.slots; i++) {
      pilotoForm.value.slotConfigs.push({
        dia,
        hora: config.horas[i] || '12:00',
        modo: 'llamativo',
        tipo: 'imagen',
        plataformas: ['facebook', 'instagram']
      })
    }
  }

  pilotoStep.value = 3
}

function toggleSlotPlatform(slot, platform) {
  const idx = slot.plataformas.indexOf(platform)
  if (idx > -1) {
    slot.plataformas.splice(idx, 1)
  } else {
    slot.plataformas.push(platform)
  }
}

function aplicarConfigATodos() {
  if (pilotoForm.value.slotConfigs.length === 0) return

  const firstConfig = pilotoForm.value.slotConfigs[0]
  for (let i = 1; i < pilotoForm.value.slotConfigs.length; i++) {
    pilotoForm.value.slotConfigs[i].modo = firstConfig.modo
    pilotoForm.value.slotConfigs[i].tipo = firstConfig.tipo
    pilotoForm.value.slotConfigs[i].plataformas = [...firstConfig.plataformas]
  }
}

async function activarPiloto() {
  if (!props.producto) return

  try {
    const data = {
      producto_id: props.producto.id,
      semanas: pilotoForm.value.semanas,
      slots_config: pilotoForm.value.slotConfigs,
      modo_revision: pilotoForm.value.modoRevision
    }

    await pilotoStore.activarPiloto(data)
    pilotoStep.value = 5
  } catch (e) {
    alert('Error activando piloto: ' + (e.response?.data?.detail || e.message))
  }
}

function capitalize(str) {
  return str.charAt(0).toUpperCase() + str.slice(1)
}

const totalSlotsPorSemana = computed(() => {
  let total = 0
  for (const config of Object.values(pilotoForm.value.diasActivos)) {
    total += config.slots
  }
  return total
})

const totalPublicaciones = computed(() => {
  return totalSlotsPorSemana.value * pilotoForm.value.semanas
})

const costoEstimado = computed(() => {
  let total = 0
  for (const slot of pilotoForm.value.slotConfigs) {
    total += slot.tipo === 'imagen' ? 0.02 : 0.10
  }
  return total * pilotoForm.value.semanas
})

const proximaGeneracion = computed(() => {
  if (pilotoForm.value.slotConfigs.length === 0) return 'N/A'

  const firstSlot = pilotoForm.value.slotConfigs[0]
  const now = new Date()
  const diasMap = {
    'lunes': 1,
    'martes': 2,
    'miercoles': 3,
    'jueves': 4,
    'viernes': 5,
    'sabado': 6,
    'domingo': 0
  }

  const targetDay = diasMap[firstSlot.dia]
  const currentDay = now.getDay()
  let daysAhead = targetDay - currentDay
  if (daysAhead < 0) daysAhead += 7

  const nextDate = new Date(now)
  nextDate.setDate(now.getDate() + daysAhead)

  const diaName = capitalize(firstSlot.dia)
  const fecha = nextDate.getDate()
  const mes = nextDate.toLocaleDateString('es-ES', { month: 'short' })

  return `${diaName} ${fecha} ${mes} a las ${firstSlot.hora}`
})

function cerrar() {
  store.stopPolling()
  emit('update:modelValue', false)
  // Reset form after close animation
  setTimeout(() => {
    // Reset manual tab
    tabActivo.value = 'manual'
    pasoActual.value = 1
    modoPrompt.value = 'ai'
    editandoPrompt.value = false
    form.value = {
      imagenBaseUrl: '',
      ideaUsuario: '',
      promptGenerado: '',
      tipoPublicacion: 'post',
      tipo: 'imagen',
      formato: 'post',
      modo: 'llamativo',
      duracionVideo: 5,
      diasSeleccionados: [],
      horaPublicacion: '18:00',
      plataformasSeleccionadas: ['facebook'],
      autoPublicar: false,
    }
    resultadoUrl.value = null
    contenidoId.value = null
    programado.value = false
    generando.value = false
    progreso.value = 0
    modoPublicacion.value = 'ahora'

    // Reset piloto tab
    pilotoForm.value = {
      semanas: 4,
      diasActivos: {},
      slotConfigs: [],
      modoRevision: 'revisar',
    }
    pilotoStep.value = 1
    activandoPiloto.value = false
    pilotoResumen.value = null
  }, 300)
}

// Initialize first photo when modal opens
watch(() => props.modelValue, (val) => {
  if (val && props.producto?.fotos?.length > 0) {
    form.value.imagenBaseUrl = props.producto.fotos[0].url_cloudinary
  } else if (val && props.producto?.foto_principal) {
    form.value.imagenBaseUrl = props.producto.foto_principal
  }
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: blur(4px);
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.modal-container {
  background: #1e293b;
  border-radius: 1rem;
  border: 1px solid rgba(255, 255, 255, 0.1);
  max-width: 700px;
  width: 100%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.step-indicator {
  position: relative;
  display: flex;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.step-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  flex: 1;
  position: relative;
  z-index: 2;
}

.step-circle {
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 50%;
  background: #334155;
  color: #9ca3af;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  transition: all 0.3s;
}

.step-item.active .step-circle {
  background: #a855f7;
  color: white;
  transform: scale(1.1);
}

.step-item.completed .step-circle {
  background: #22c55e;
  color: white;
}

.step-label {
  font-size: 0.75rem;
  color: #9ca3af;
  text-align: center;
}

.step-item.active .step-label {
  color: white;
  font-weight: 600;
}

.step-progress-bar {
  position: absolute;
  top: 2.75rem;
  left: 25%;
  right: 25%;
  height: 2px;
  background: #334155;
  z-index: 1;
}

.step-progress-fill {
  height: 100%;
  background: #a855f7;
  transition: width 0.5s ease;
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 1.5rem;
}

.step-content {
  animation: fadeIn 0.3s;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.photo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 0.75rem;
}

.photo-card {
  position: relative;
  aspect-ratio: 1;
  border-radius: 0.5rem;
  overflow: hidden;
  cursor: pointer;
  border: 2px solid transparent;
  transition: all 0.2s;
}

.photo-card:hover {
  transform: scale(1.05);
  border-color: #9ca3af;
}

.photo-card.selected {
  border-color: #a855f7;
  box-shadow: 0 0 0 4px rgba(168, 85, 247, 0.2);
}

.photo-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.photo-check {
  position: absolute;
  top: 0.5rem;
  right: 0.5rem;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 50%;
  background: #a855f7;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.upload-label {
  display: inline-block;
}

.upload-button {
  display: inline-block;
  padding: 0.5rem 1rem;
  background: #334155;
  color: white;
  border-radius: 0.5rem;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.2s;
}

.upload-button:hover {
  background: #475569;
}

.photo-preview {
  border-radius: 0.5rem;
  overflow: hidden;
  max-width: 300px;
}

.preview-img {
  width: 100%;
  height: auto;
}

.tabs {
  display: flex;
  gap: 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.tab {
  padding: 0.75rem 1.5rem;
  background: transparent;
  color: #9ca3af;
  border: none;
  border-bottom: 2px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.875rem;
  font-weight: 500;
}

.tab:hover {
  color: white;
}

.tab.active {
  color: #a855f7;
  border-bottom-color: #a855f7;
}

.label {
  display: block;
  color: white;
  font-size: 0.875rem;
  font-weight: 600;
  margin-bottom: 0.5rem;
}

.style-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 0.75rem;
}

.style-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  padding: 1rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: all 0.2s;
}

.style-card:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.style-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.style-icon {
  font-size: 2rem;
}

.style-name {
  color: white;
  font-size: 0.875rem;
  font-weight: 500;
}

.modo-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.75rem;
}

.modo-card {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: all 0.2s;
}

.modo-card:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.modo-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.modo-icon {
  font-size: 2rem;
  flex-shrink: 0;
}

.modo-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  flex: 1;
}

.modo-name {
  color: white;
  font-size: 0.875rem;
  font-weight: 600;
}

.modo-description {
  color: #9ca3af;
  font-size: 0.75rem;
  line-height: 1.2;
}

.formato-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.75rem;
}

.formato-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.25rem;
  padding: 0.75rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: all 0.2s;
}

.formato-card:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.formato-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.formato-icon {
  font-size: 1.5rem;
}

.formato-name {
  color: white;
  font-size: 0.875rem;
  font-weight: 500;
}

.formato-ratio {
  color: #9ca3af;
  font-size: 0.75rem;
}

.duracion-buttons {
  display: flex;
  gap: 0.75rem;
}

.duration-btn {
  flex: 1;
  padding: 0.75rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  color: white;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.875rem;
}

.duration-btn:hover {
  border-color: #9ca3af;
}

.duration-btn.active {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.prompt-mode-toggle {
  display: flex;
  gap: 0.75rem;
  padding: 0.25rem;
  background: #0f172a;
  border-radius: 0.75rem;
  border: 1px solid #334155;
}

.toggle-option {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 0.75rem 1rem;
  background: transparent;
  border: none;
  border-radius: 0.5rem;
  color: #9ca3af;
  cursor: pointer;
  transition: all 0.3s;
  font-size: 0.875rem;
  font-weight: 500;
}

.toggle-option:hover {
  color: white;
  background: rgba(255, 255, 255, 0.05);
}

.toggle-option.active {
  background: linear-gradient(135deg, #7c3aed, #a855f7);
  color: white;
  box-shadow: 0 2px 8px rgba(168, 85, 247, 0.3);
}

.toggle-icon {
  font-size: 1.125rem;
}

.toggle-text {
  font-weight: 600;
}

.prompt-section {
  animation: fadeIn 0.3s ease-in-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.textarea {
  width: 100%;
  padding: 0.75rem;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 0.5rem;
  color: white;
  font-size: 0.875rem;
  outline: none;
  transition: border-color 0.2s;
  resize: vertical;
}

.textarea:focus {
  border-color: #a855f7;
}

.btn-generate-prompt {
  margin-top: 0.75rem;
  padding: 0.625rem 1.25rem;
  background: linear-gradient(135deg, #7c3aed, #a855f7);
  color: white;
  border: none;
  border-radius: 0.5rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-generate-prompt:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(168, 85, 247, 0.3);
}

.btn-generate-prompt:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.prompt-display {
  padding: 1rem;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 0.75rem;
}

.prompt-box {
  color: #d1d5db;
  font-size: 0.875rem;
  line-height: 1.5;
  white-space: pre-wrap;
}

.generation-progress {
  text-align: center;
  padding: 1.5rem;
  background: #0f172a;
  border-radius: 0.75rem;
}

.spinner {
  width: 3rem;
  height: 3rem;
  border: 3px solid #334155;
  border-top-color: #a855f7;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin: 0 auto;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.progress-bar {
  width: 100%;
  height: 0.5rem;
  background: #334155;
  border-radius: 1rem;
  overflow: hidden;
  margin-top: 1rem;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #7c3aed, #a855f7);
  transition: width 0.5s ease;
}

.result-preview {
  padding: 1.5rem;
  background: #0f172a;
  border-radius: 0.75rem;
  border: 2px solid #a855f7;
}

.result-img,
.result-video {
  width: 100%;
  border-radius: 0.5rem;
  margin-bottom: 1rem;
}

.result-actions {
  display: flex;
  gap: 0.75rem;
}

.result-thumb {
  width: 150px;
  height: 150px;
  border-radius: 0.75rem;
  overflow: hidden;
  margin-bottom: 1rem;
}

.result-thumb img,
.result-thumb video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.publish-mode-options {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.publish-option-card {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1.25rem;
  background: #0f172a;
  border: 2px solid #1e293b;
  border-radius: 0.75rem;
  cursor: pointer;
  transition: all 0.2s;
}

.publish-option-card:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.publish-option-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.option-icon {
  font-size: 2rem;
  flex-shrink: 0;
}

.option-content {
  flex: 1;
}

.option-title {
  font-size: 1rem;
  font-weight: 700;
  color: white;
  margin-bottom: 0.25rem;
}

.option-desc {
  font-size: 0.75rem;
  color: #9ca3af;
}

.days-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 0.5rem;
}

.day-btn {
  padding: 0.75rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.5rem;
  color: white;
  cursor: pointer;
  transition: all 0.2s;
  font-weight: 600;
}

.day-btn:hover {
  border-color: #9ca3af;
}

.day-btn.active {
  border-color: #a855f7;
  background: #a855f7;
}

.select {
  width: 100%;
  padding: 0.75rem;
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 0.5rem;
  color: white;
  font-size: 0.875rem;
  outline: none;
  cursor: pointer;
}

.platform-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.75rem;
}

.platform-card {
  padding: 0.75rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  color: white;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.875rem;
}

.platform-card:hover {
  border-color: #9ca3af;
}

.platform-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.toggle-checkbox {
  width: 2.5rem;
  height: 1.25rem;
  appearance: none;
  background: #334155;
  border-radius: 1rem;
  position: relative;
  cursor: pointer;
  transition: background 0.2s;
}

.toggle-checkbox:checked {
  background: #a855f7;
}

.toggle-checkbox::before {
  content: '';
  position: absolute;
  width: 1rem;
  height: 1rem;
  background: white;
  border-radius: 50%;
  top: 0.125rem;
  left: 0.125rem;
  transition: left 0.2s;
}

.toggle-checkbox:checked::before {
  left: 1.25rem;
}

.success-message {
  text-align: center;
  padding: 2rem;
  background: rgba(34, 197, 94, 0.1);
  border: 1px solid #22c55e;
  border-radius: 0.75rem;
}

.confetti {
  font-size: 3rem;
  margin-bottom: 0.5rem;
  animation: bounce 0.6s ease-in-out infinite;
}

@keyframes bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.modal-footer {
  display: flex;
  justify-content: space-between;
  padding: 1.5rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.btn-primary {
  padding: 0.75rem 1.5rem;
  background: linear-gradient(135deg, #7c3aed, #a855f7);
  color: white;
  border: none;
  border-radius: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(168, 85, 247, 0.4);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 0.75rem 1.5rem;
  background: #334155;
  color: white;
  border: none;
  border-radius: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover {
  background: #475569;
}

.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.3s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.3s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* ═══════════════════════════════════════ */
/* TABS */
/* ═══════════════════════════════════════ */

.modal-tabs {
  display: flex;
  gap: 0;
  padding: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  background: #0f172a;
}

.tab-button {
  flex: 1;
  padding: 1rem 1.5rem;
  background: transparent;
  border: none;
  border-bottom: 3px solid transparent;
  color: #9ca3af;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.tab-button:hover {
  color: white;
  background: rgba(255, 255, 255, 0.05);
}

.tab-button.active {
  color: white;
  background: #1e293b;
  border-bottom-color: #a855f7;
}

/* ═══════════════════════════════════════ */
/* PILOTO TAB */
/* ═══════════════════════════════════════ */

.piloto-tab {
  padding: 1.5rem;
  max-height: 60vh;
  overflow-y: auto;
}

.piloto-header {
  text-align: center;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.piloto-product-img {
  width: 120px;
  height: 120px;
  object-fit: cover;
  border-radius: 0.75rem;
  margin: 0.75rem auto 0;
  border: 2px solid #334155;
}

.piloto-step {
  animation: fadeIn 0.3s ease-in-out;
}

.piloto-step-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: white;
  margin-bottom: 1.5rem;
}

.piloto-number-input {
  width: 100%;
  padding: 1rem;
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  color: white;
  font-size: 1.5rem;
  font-weight: 700;
  text-align: center;
  outline: none;
  transition: border-color 0.2s;
}

.piloto-number-input:focus {
  border-color: #a855f7;
}

.piloto-helper {
  color: #9ca3af;
  font-size: 0.875rem;
  margin-top: 0.75rem;
  text-align: center;
}

.dias-buttons {
  display: flex;
  gap: 0.5rem;
  justify-content: center;
  margin-bottom: 1.5rem;
}

.dia-btn {
  width: 3rem;
  height: 3rem;
  border-radius: 0.75rem;
  background: #0f172a;
  border: 2px solid #334155;
  color: #9ca3af;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.dia-btn:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.dia-btn.active {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.15);
  color: white;
}

.dia-config-card {
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 0.75rem;
  padding: 1rem;
  margin-bottom: 1rem;
}

.dia-config-title {
  font-size: 1rem;
  font-weight: 700;
  color: white;
  margin-bottom: 0.75rem;
}

.slot-count-buttons {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.slot-btn {
  flex: 1;
  padding: 0.625rem;
  background: #1e293b;
  border: 2px solid #334155;
  border-radius: 0.5rem;
  color: white;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.slot-btn:hover {
  border-color: #9ca3af;
}

.slot-btn.active {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.15);
}

.hora-selector {
  margin-bottom: 0.75rem;
}

.hora-select {
  width: 100%;
  padding: 0.625rem;
  background: #1e293b;
  border: 1px solid #334155;
  border-radius: 0.5rem;
  color: white;
  font-size: 0.875rem;
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s;
}

.hora-select:focus {
  border-color: #a855f7;
}

.piloto-summary-box {
  background: rgba(168, 85, 247, 0.1);
  border: 1px solid #a855f7;
  border-radius: 0.75rem;
  padding: 1rem;
  text-align: center;
  margin-top: 1rem;
}

.slot-configs-grid {
  display: grid;
  gap: 1rem;
  margin-bottom: 1rem;
}

.slot-config-card {
  background: #0f172a;
  border: 1px solid #334155;
  border-radius: 0.75rem;
  padding: 1rem;
}

.slot-config-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid #334155;
}

.slot-day {
  font-weight: 700;
  color: white;
  font-size: 1rem;
}

.slot-time {
  color: #a855f7;
  font-weight: 600;
  font-size: 0.875rem;
}

.slot-config-row {
  margin-bottom: 0.75rem;
}

.slot-config-row:last-child {
  margin-bottom: 0;
}

.config-select {
  width: 100%;
  padding: 0.5rem;
  background: #1e293b;
  border: 1px solid #334155;
  border-radius: 0.5rem;
  color: white;
  font-size: 0.875rem;
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s;
}

.config-select:focus {
  border-color: #a855f7;
}

.tipo-toggle,
.platform-buttons {
  display: flex;
  gap: 0.5rem;
}

.tipo-btn,
.platform-btn {
  flex: 1;
  padding: 0.5rem;
  background: #1e293b;
  border: 2px solid #334155;
  border-radius: 0.5rem;
  color: #9ca3af;
  font-size: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.tipo-btn:hover,
.platform-btn:hover {
  border-color: #9ca3af;
}

.tipo-btn.active,
.platform-btn.active {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.15);
  color: white;
}

.platform-btn.ambas {
  flex: auto;
}

.revision-options {
  display: grid;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.revision-card {
  background: #0f172a;
  border: 2px solid #334155;
  border-radius: 0.75rem;
  padding: 1.25rem;
  cursor: pointer;
  transition: all 0.2s;
}

.revision-card:hover {
  border-color: #9ca3af;
  transform: translateY(-2px);
}

.revision-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}

.revision-icon {
  font-size: 2.5rem;
  margin-bottom: 0.75rem;
}

.revision-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: white;
  margin-bottom: 0.5rem;
}

.revision-desc {
  color: #9ca3af;
  font-size: 0.875rem;
  line-height: 1.5;
}

.piloto-summary-card {
  background: #0f172a;
  border: 2px solid #a855f7;
  border-radius: 0.75rem;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.625rem 0;
  border-bottom: 1px solid #334155;
}

.summary-row:last-child {
  border-bottom: none;
}

.summary-label {
  color: #9ca3af;
  font-size: 0.875rem;
}

.summary-value {
  color: white;
  font-weight: 600;
  font-size: 0.875rem;
}

.btn-primary-large {
  width: 100%;
  padding: 1rem 2rem;
  background: linear-gradient(135deg, #7c3aed, #a855f7);
  color: white;
  border: none;
  border-radius: 0.75rem;
  font-size: 1.125rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary-large:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(168, 85, 247, 0.4);
}

.btn-primary-large:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.piloto-success {
  text-align: center;
  padding: 3rem 1.5rem;
}

.success-icon {
  font-size: 5rem;
  margin-bottom: 1rem;
  animation: bounce 0.6s ease-in-out;
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-20px);
  }
}

/* ═══════════════════════════════════════ */
/* TIPO PUBLICACIÓN CARDS */
/* ═══════════════════════════════════════ */
.tipo-publicacion-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 1.5rem;
}
.tipo-pub-card {
  background: #1a1a2e;
  border: 1.5px solid #2a2a3a;
  border-radius: 12px;
  padding: 16px 12px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  transition: all 0.2s;
}
.tipo-pub-card:hover {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.05);
}
.tipo-pub-card.selected {
  border-color: #a855f7;
  background: rgba(168, 85, 247, 0.1);
}
.tipo-pub-icon { font-size: 24px; }
.tipo-pub-nombre {
  font-size: 14px;
  font-weight: 600;
  color: white;
}
.tipo-pub-desc {
  font-size: 11px;
  color: #6b7280;
  text-align: center;
}
</style>
