<template>
  <div class="max-w-5xl mx-auto pb-24 px-6 sm:px-8 select-none bg-[#0a0a0f] min-h-screen font-sans">

    <header class="mb-12 pt-12 flex flex-col md:flex-row md:items-end justify-between gap-6 border-b border-[#2a2a3a]/50 pb-8">
      <div>
        <div class="flex items-center gap-3 mb-3">
          <div class="p-2.5 bg-purple-500/10 border border-purple-500/20 rounded-xl shadow-inner shadow-purple-500/10">
            <svg xmlns="http://www.w3.org/2000/svg" class="w-6 h-6 text-purple-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>
              <circle cx="12" cy="12" r="3"/>
            </svg>
          </div>
          <h1 class="text-3xl font-extrabold text-white tracking-tight">Información del Negocio</h1>
        </div>
        <p class="text-slate-400 text-sm md:text-base max-w-2xl leading-relaxed">
          Gestiona la identidad de tu negocio, métodos de pago, logística y define el comportamiento de tu <span class="text-purple-400 font-medium">bot de ventas con IA</span>.
        </p>
      </div>
    </header>

    <div v-if="cargando" class="flex flex-col items-center justify-center py-32">
      <div class="w-10 h-10 border-2 border-[#2a2a3a] border-t-purple-500 rounded-full animate-spin mb-6 shadow-[0_0_15px_rgba(168,85,247,0.2)]"></div>
      <p class="text-slate-400 text-sm font-medium animate-pulse">Sincronizando espacio de trabajo...</p>
    </div>

    <div v-else class="grid grid-cols-1 gap-10">

      <!-- ── INFORMACIÓN GENERAL ─────────────────────────────────── -->
      <section class="group relative bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden transition-all duration-300 hover:border-purple-500/20 hover:shadow-lg hover:shadow-purple-500/5">
        <div class="px-8 py-6 border-b border-[#2a2a3a]/50 flex items-center justify-between bg-gradient-to-r from-[#1a1a24] to-transparent">
          <div class="flex items-center gap-4">
            <span class="text-2xl drop-shadow-md">🏪</span>
            <div>
              <h2 class="text-base font-semibold text-slate-100">Información General</h2>
              <p class="text-xs text-slate-500 mt-0.5">Identidad corporativa y redes sociales</p>
            </div>
          </div>
          <button v-if="!editando.basica" @click="iniciarEdicion('basica')"
            class="px-4 py-2 text-xs font-medium text-slate-300 bg-[#2a2a3a]/40 border border-[#3f3f4e]/50 rounded-lg transition-all duration-200 hover:bg-[#2a2a3a] hover:text-white hover:border-[#3f3f4e] active:scale-95">
            Editar información
          </button>
        </div>

        <Transition name="section-fade" mode="out-in">
          <div v-if="!editando.basica" key="view" class="p-8 grid grid-cols-1 lg:grid-cols-5 gap-8">
            <div class="lg:col-span-3 space-y-7">
              <div>
                <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2 block">Nombre Comercial</label>
                <p v-if="form.nombre_negocio" class="text-lg font-medium text-slate-200">{{ form.nombre_negocio }}</p>
                <p v-else class="text-sm text-slate-500 italic">No has definido el nombre de tu marca. ¡Hazlo para generar confianza!</p>
              </div>
              <div>
                <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2 block">Biografía / Descripción</label>
                <p v-if="form.descripcion" class="text-sm text-slate-300 leading-relaxed">{{ form.descripcion }}</p>
                <p v-else class="text-sm text-slate-500 italic">Cuéntale a tus clientes qué hace especial a tu negocio.</p>
              </div>
              <div>
                <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2 block">Modalidad de Venta</label>
                <span class="inline-flex items-center gap-1.5 px-3 py-1 bg-[#1a1a24] border border-[#2a2a3a] rounded-full text-xs font-medium text-slate-300">
                  <span class="w-1.5 h-1.5 rounded-full" :class="{'bg-blue-400': form.modalidad==='virtual', 'bg-emerald-400': form.modalidad==='presencial', 'bg-purple-400': form.modalidad==='ambas'}"></span>
                  {{ { presencial:'Local Físico', virtual:'E-Commerce (Virtual)', ambas:'Omnicanal (Físico y Virtual)' }[form.modalidad] ?? form.modalidad }}
                </span>
              </div>
            </div>

            <div class="lg:col-span-2 flex flex-col gap-4 p-5 bg-[#0a0a0f]/60 rounded-xl border border-[#2a2a3a]/60">
              <h3 class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1">Contacto y Enlaces</h3>
              <div class="flex items-center gap-3 text-sm">
                <span class="text-slate-500 w-5 text-center">📞</span>
                <span :class="form.telefono ? 'text-slate-200 font-mono' : 'text-slate-600 italic'">{{ form.telefono || 'Sin teléfono' }}</span>
              </div>
              <div class="flex items-center gap-3 text-sm">
                <span class="text-slate-500 w-5 text-center">💬</span>
                <span :class="form.whatsapp ? 'text-emerald-400 font-mono' : 'text-slate-600 italic'">{{ form.whatsapp || 'Sin WhatsApp' }}</span>
              </div>
              <div class="h-px w-full bg-[#2a2a3a]/50 my-2"></div>
              <div class="flex items-center gap-3 text-sm overflow-hidden">
                <span class="text-slate-500 w-5 text-center">📷</span>
                <span :class="form.instagram_url ? 'text-slate-300 hover:text-purple-400 transition-colors cursor-pointer truncate' : 'text-slate-600 italic'">{{ form.instagram_url || 'Instagram no vinculado' }}</span>
              </div>
              <div class="flex items-center gap-3 text-sm overflow-hidden">
                <span class="text-slate-500 w-5 text-center">📘</span>
                <span :class="form.facebook_url ? 'text-slate-300 hover:text-blue-400 transition-colors cursor-pointer truncate' : 'text-slate-600 italic'">{{ form.facebook_url || 'Facebook no vinculado' }}</span>
              </div>
            </div>
          </div>

          <div v-else key="edit" class="p-8 bg-[#1a1a24]/50">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Nombre del negocio</label>
                <input v-model="draft.nombre_negocio" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600" placeholder="Ej: TechStore Medellín" />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Modalidad</label>
                <select v-model="draft.modalidad" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 appearance-none cursor-pointer">
                  <option value="presencial">🏬 Local Físico Exclusivo</option>
                  <option value="virtual">💻 Tienda Virtual (E-Commerce)</option>
                  <option value="ambas">🌐 Ambas (Omnicanal)</option>
                </select>
              </div>
            </div>
            <div class="mb-6">
              <label class="block text-xs font-medium text-slate-400 mb-2">Descripción corta</label>
              <textarea v-model="draft.descripcion" rows="3" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-3 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 resize-none" placeholder="Describe brevemente lo que ofreces a tus clientes..."></textarea>
            </div>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Teléfono fijo / Móvil</label>
                <input v-model="draft.telefono" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600" placeholder="Ej: 604 123 4567" />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">WhatsApp de Ventas</label>
                <input v-model="draft.whatsapp" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600" placeholder="Ej: +57 300 123 4567" />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Usuario Instagram</label>
                <input v-model="draft.instagram_url" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600" placeholder="Ej: @tu_negocio o URL" />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Enlace Facebook</label>
                <input v-model="draft.facebook_url" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600" placeholder="URL de tu Fanpage" />
              </div>
            </div>
            <div class="flex items-center justify-end gap-3 pt-6 border-t border-[#2a2a3a]/50">
              <button @click="cancelarEdicion('basica')" class="px-5 py-2.5 text-sm font-medium text-slate-400 hover:text-slate-200 hover:bg-white/5 rounded-xl transition-all duration-200">Cancelar</button>
              <button @click="guardarSeccion('basica')" :disabled="guardandoSeccion === 'basica'" class="px-6 py-2.5 rounded-xl text-sm font-semibold text-white bg-purple-600 hover:bg-purple-500 shadow-lg shadow-purple-900/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
                {{ guardandoSeccion === 'basica' ? 'Guardando...' : 'Guardar Cambios' }}
              </button>
            </div>
          </div>
        </Transition>
      </section>

      <!-- ── UBICACIÓN FÍSICA ────────────────────────────────────── -->
      <section v-if="form.modalidad !== 'virtual'" class="group relative bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden transition-all duration-300 hover:border-blue-500/20 hover:shadow-lg hover:shadow-blue-500/5">
        <div class="px-8 py-6 border-b border-[#2a2a3a]/50 flex items-center justify-between bg-gradient-to-r from-[#1a1a24] to-transparent">
          <div class="flex items-center gap-4">
            <span class="text-2xl drop-shadow-md">📍</span>
            <div>
              <h2 class="text-base font-semibold text-slate-100">Ubicación Física</h2>
              <p class="text-xs text-slate-500 mt-0.5">Dirección y horarios de tu local</p>
            </div>
          </div>
          <button v-if="!editando.ubicacion" @click="iniciarEdicion('ubicacion')" class="px-4 py-2 text-xs font-medium text-slate-300 bg-[#2a2a3a]/40 border border-[#3f3f4e]/50 rounded-lg transition-all duration-200 hover:bg-[#2a2a3a] hover:text-white hover:border-[#3f3f4e] active:scale-95">
            Actualizar ubicación
          </button>
        </div>

        <Transition name="section-fade" mode="out-in">
          <div v-if="!editando.ubicacion" key="view" class="p-8 grid grid-cols-1 md:grid-cols-2 gap-8">
            <div class="space-y-6">
              <div class="grid grid-cols-2 gap-6">
                <div>
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Ciudad</label>
                  <span class="text-sm font-medium text-slate-200">{{ form.ciudad || 'No especificada' }}</span>
                </div>
                <div>
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Barrio / Sector</label>
                  <span class="text-sm font-medium text-slate-200">{{ form.barrio || 'No especificado' }}</span>
                </div>
              </div>
              <div>
                <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Dirección Exacta</label>
                <p class="text-sm font-medium text-slate-200">{{ form.direccion || 'Falta configurar dirección' }}</p>
              </div>
            </div>

            <div class="flex flex-col gap-3 p-5 bg-[#0a0a0f]/60 rounded-xl border border-[#2a2a3a]/60">
              <div class="flex items-center gap-2">
                <span class="relative flex h-2.5 w-2.5">
                  <span v-if="form.horario_atencion" class="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                  <span class="relative inline-flex rounded-full h-2.5 w-2.5" :class="form.horario_atencion ? 'bg-blue-500' : 'bg-slate-600'"></span>
                </span>
                <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Horarios Operativos</label>
              </div>
              <p class="text-sm text-slate-300 leading-relaxed">
                {{ form.horario_atencion || 'Aún no has definido tus horarios de atención al público. Esto es crucial para que el bot informe correctamente.' }}
              </p>
            </div>
          </div>

          <div v-else key="edit" class="p-8 bg-[#1a1a24]/50">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Ciudad</label>
                <input v-model="draft.ciudad" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-blue-500/70 focus:ring-2 focus:ring-blue-500/20 placeholder:text-slate-600" placeholder="Ej: Bogotá" />
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Barrio o Sector</label>
                <input v-model="draft.barrio" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-blue-500/70 focus:ring-2 focus:ring-blue-500/20 placeholder:text-slate-600" placeholder="Ej: Chapinero" />
              </div>
              <div class="md:col-span-2">
                <label class="block text-xs font-medium text-slate-400 mb-2">Dirección completa y referencias</label>
                <input v-model="draft.direccion" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-blue-500/70 focus:ring-2 focus:ring-blue-500/20 placeholder:text-slate-600" placeholder="Ej: Cra 15 # 85-20, Local 102 (Frente al parque)" />
              </div>
              <div class="md:col-span-2">
                <label class="block text-xs font-medium text-slate-400 mb-2">Horario de Atención</label>
                <input v-model="draft.horario_atencion" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-blue-500/70 focus:ring-2 focus:ring-blue-500/20 placeholder:text-slate-600" placeholder="Ej: Lunes a Viernes de 9:00 AM a 6:00 PM. Sábados hasta las 2:00 PM." />
              </div>
            </div>
            <div class="flex items-center justify-end gap-3 pt-6 border-t border-[#2a2a3a]/50">
              <button @click="cancelarEdicion('ubicacion')" class="px-5 py-2.5 text-sm font-medium text-slate-400 hover:text-slate-200 hover:bg-white/5 rounded-xl transition-all duration-200">Cancelar</button>
              <button @click="guardarSeccion('ubicacion')" :disabled="guardandoSeccion === 'ubicacion'" class="px-6 py-2.5 rounded-xl text-sm font-semibold text-white bg-blue-600 hover:bg-blue-500 shadow-lg shadow-blue-900/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
                {{ guardandoSeccion === 'ubicacion' ? 'Guardando...' : 'Guardar Ubicación' }}
              </button>
            </div>
          </div>
        </Transition>
      </section>

      <!-- ── FINANZAS Y PAGOS ────────────────────────────────────── -->
      <section class="group relative bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden transition-all duration-300 hover:border-emerald-500/20 hover:shadow-lg hover:shadow-emerald-500/5">
        <div class="px-8 py-6 border-b border-[#2a2a3a]/50 flex items-center justify-between bg-gradient-to-r from-[#1a1a24] to-transparent">
          <div class="flex items-center gap-4">
            <span class="text-2xl drop-shadow-md">💳</span>
            <div>
              <h2 class="text-base font-semibold text-slate-100">Finanzas y Pagos</h2>
              <p class="text-xs text-slate-500 mt-0.5">Medios de pago que ofreces a tus clientes</p>
            </div>
          </div>
          <button v-if="!editando.pagos" @click="iniciarEdicion('pagos')" class="px-4 py-2 text-xs font-medium text-slate-300 bg-[#2a2a3a]/40 border border-[#3f3f4e]/50 rounded-lg transition-all duration-200 hover:bg-[#2a2a3a] hover:text-white hover:border-[#3f3f4e] active:scale-95">
            Configurar pagos
          </button>
        </div>

        <Transition name="section-fade" mode="out-in">
          <div v-if="!editando.pagos" key="view" class="p-8">
            <div v-if="metodosActivos.length || mediosPersonalizados.length" class="flex flex-wrap gap-3 mb-2">
              <div v-for="metodo in metodosActivos" :key="metodo.campo" class="flex items-center gap-2.5 px-4 py-2 bg-[#1a1a24] border border-[#2a2a3a] rounded-full shadow-sm">
                <span class="text-base">{{ metodo.icon }}</span>
                <span class="text-sm font-medium text-slate-200">{{ metodo.label }}</span>
              </div>
              <div v-for="(m, i) in mediosPersonalizados" :key="'c'+i" class="flex items-center gap-2.5 px-4 py-2 bg-[#1a1a24] border border-purple-500/20 rounded-full shadow-sm">
                <span class="text-base">{{ m.emoji }}</span>
                <span class="text-sm font-medium text-slate-200">{{ m.nombre }}</span>
              </div>
            </div>
            <div v-else class="mb-2 p-4 bg-[#0a0a0f]/60 border border-dashed border-[#2a2a3a] rounded-xl text-slate-500 text-sm italic">
              No has seleccionado ningún método de pago. El bot de ventas no sabrá cómo indicar a los clientes que te paguen.
            </div>
          </div>

          <div v-else key="edit" class="p-8 bg-[#1a1a24]/50">
            <label class="block text-xs font-medium text-slate-400 mb-4">Selecciona los métodos que aceptas:</label>
            <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-4 mb-8">
              <button v-for="metodo in METODOS_PAGO" :key="metodo.campo"
                @click="draft[metodo.campo] = !draft[metodo.campo]"
                :class="[
                  'relative flex flex-col items-center justify-center p-5 rounded-xl border transition-all duration-200 gap-3 outline-none',
                  draft[metodo.campo]
                    ? 'border-emerald-500/50 bg-emerald-500/10 shadow-[0_0_15px_rgba(16,185,129,0.05)] text-emerald-400'
                    : 'border-[#2a2a3a] bg-[#0a0a0f] hover:border-slate-600 text-slate-400 hover:bg-[#13131a]'
                ]">
                <span class="text-2xl">{{ metodo.icon }}</span>
                <span class="text-xs font-semibold tracking-wide">{{ metodo.label }}</span>
                <div v-if="draft[metodo.campo]" class="absolute top-2 right-2">
                  <svg class="w-4 h-4 text-emerald-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>
                </div>
              </button>
            </div>
            <!-- Medios personalizados: tarjetas existentes -->
            <div v-if="draftMediosPersonalizados.length" class="grid grid-cols-3 gap-3 mb-4">
              <div v-for="(m, i) in draftMediosPersonalizados" :key="i"
                class="relative flex flex-col items-center justify-center p-4 bg-[#1e293b] border border-[#2a2a3a] rounded-xl gap-2 min-h-[90px]">
                <button @click="draftMediosPersonalizados.splice(i, 1)"
                  class="absolute top-2 right-2 text-slate-600 hover:text-red-400 transition-colors text-xs leading-none p-1">✕</button>
                <span class="text-2xl">{{ m.emoji }}</span>
                <span class="text-xs font-semibold text-slate-200 text-center leading-tight">{{ m.nombre }}</span>
              </div>
            </div>

            <!-- Agregar nuevo medio -->
            <div v-if="draftMediosPersonalizados.length < 6" class="p-4 bg-[#0a0a0f]/60 border border-dashed border-[#2a2a3a] rounded-xl mb-2">
              <label class="block text-xs font-medium text-slate-400 mb-3">Agregar medio personalizado</label>
              <div class="flex gap-2 items-start">
                <!-- Emoji picker -->
                <div class="relative">
                  <button @click="showEmojiPicker = !showEmojiPicker"
                    class="w-11 h-10 flex items-center justify-center bg-[#1a1a24] border border-[#2a2a3a] rounded-xl text-xl hover:border-slate-500 transition-colors">
                    {{ nuevoMedio.emoji }}
                  </button>
                  <div v-if="showEmojiPicker"
                    class="absolute left-0 top-12 z-10 flex gap-1.5 p-2 bg-[#1e293b] border border-[#2a2a3a] rounded-xl shadow-xl">
                    <button v-for="e in EMOJIS_PAGO" :key="e" @click="nuevoMedio.emoji = e; showEmojiPicker = false"
                      class="w-9 h-9 flex items-center justify-center text-xl hover:bg-[#2a2a3a] rounded-lg transition-colors"
                      :class="nuevoMedio.emoji === e ? 'bg-purple-500/20 ring-1 ring-purple-500/50' : ''">
                      {{ e }}
                    </button>
                  </div>
                </div>
                <!-- Nombre input -->
                <input v-model="nuevoMedio.nombre" @keyup.enter="agregarMedioPersonalizado"
                  maxlength="30"
                  class="flex-1 bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-3 py-2.5 text-sm focus:outline-none focus:border-emerald-500/70 focus:ring-2 focus:ring-emerald-500/20 placeholder:text-slate-600"
                  placeholder="Nombre del medio de pago (ej: Banco Bogotá)" />
                <button @click="agregarMedioPersonalizado"
                  class="px-4 py-2.5 rounded-xl text-sm font-semibold text-white bg-emerald-700 hover:bg-emerald-600 transition-colors shrink-0">
                  Agregar
                </button>
              </div>
              <p v-if="errorNuevoMedio" class="mt-2 text-xs text-red-400">{{ errorNuevoMedio }}</p>
              <p class="mt-1.5 text-[11px] text-slate-600">{{ draftMediosPersonalizados.length }}/6 medios personalizados</p>
            </div>
            <div class="flex items-center justify-end gap-3 pt-8 border-t border-[#2a2a3a]/50">
              <button @click="cancelarEdicion('pagos')" class="px-5 py-2.5 text-sm font-medium text-slate-400 hover:text-slate-200 hover:bg-white/5 rounded-xl transition-all duration-200">Cancelar</button>
              <button @click="guardarSeccion('pagos')" :disabled="guardandoSeccion === 'pagos'" class="px-6 py-2.5 rounded-xl text-sm font-semibold text-white bg-emerald-600 hover:bg-emerald-500 shadow-lg shadow-emerald-900/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
                {{ guardandoSeccion === 'pagos' ? 'Guardando...' : 'Confirmar Métodos' }}
              </button>
            </div>
          </div>
        </Transition>
      </section>

      <!-- ── LOGÍSTICA Y GARANTÍAS ──────────────────────────────── -->
      <section class="group relative bg-[#13131a]/80 backdrop-blur-md border border-[#2a2a3a] rounded-2xl overflow-hidden transition-all duration-300 hover:border-orange-500/20 hover:shadow-lg hover:shadow-orange-500/5">
        <div class="px-8 py-6 border-b border-[#2a2a3a]/50 flex items-center justify-between bg-gradient-to-r from-[#1a1a24] to-transparent">
          <div class="flex items-center gap-4">
            <span class="text-2xl drop-shadow-md">🚚</span>
            <div>
              <h2 class="text-base font-semibold text-slate-100">Logística y Garantías</h2>
              <p class="text-xs text-slate-500 mt-0.5">Envíos, costos y políticas de respaldo</p>
            </div>
          </div>
          <button v-if="!editando.envios" @click="iniciarEdicion('envios')" class="px-4 py-2 text-xs font-medium text-slate-300 bg-[#2a2a3a]/40 border border-[#3f3f4e]/50 rounded-lg transition-all duration-200 hover:bg-[#2a2a3a] hover:text-white hover:border-[#3f3f4e] active:scale-95">
            Ajustar logística
          </button>
        </div>

        <Transition name="section-fade" mode="out-in">
          <div v-if="!editando.envios" key="view" class="p-8">
            <div class="flex flex-col md:flex-row gap-6 mb-8">
              <div class="flex-1 p-5 bg-[#0a0a0f]/60 rounded-xl border border-[#2a2a3a]/60 flex items-center justify-between">
                <div>
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Servicio a Domicilio Propio</label>
                  <div class="flex items-center gap-2 mt-1">
                    <span class="relative flex h-2 w-2">
                      <span :class="form.hace_domicilios ? 'bg-orange-500' : 'bg-slate-600'" class="relative inline-flex rounded-full h-2 w-2"></span>
                    </span>
                    <span class="text-sm font-medium" :class="form.hace_domicilios ? 'text-slate-200' : 'text-slate-500'">
                      {{ form.hace_domicilios ? 'Habilitado en la ciudad' : 'No disponible por ahora' }}
                    </span>
                  </div>
                </div>
                <div v-if="form.hace_domicilios" class="text-right border-l border-[#2a2a3a] pl-5">
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-1 block">Tarifa Base</label>
                  <p class="text-lg font-mono text-orange-400 font-medium">{{ formatCOP(form.costo_domicilio) }}</p>
                </div>
              </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div>
                <label class="flex items-center gap-2 text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-3">
                  <svg class="w-4 h-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path></svg>
                  Política de Garantía
                </label>
                <p v-if="form.politica_garantia" class="text-sm text-slate-300 leading-relaxed">{{ form.politica_garantia }}</p>
                <p v-else class="text-sm text-slate-600 italic">No has definido tus términos de garantía.</p>
              </div>
              <div>
                <label class="flex items-center gap-2 text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-3">
                  <svg class="w-4 h-4 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"></path></svg>
                  Política de Devolución
                </label>
                <p v-if="form.politica_devolucion" class="text-sm text-slate-300 leading-relaxed">{{ form.politica_devolucion }}</p>
                <p v-else class="text-sm text-slate-600 italic">No has definido tus términos de devolución.</p>
              </div>
            </div>
          </div>

          <div v-else key="edit" class="p-8 bg-[#1a1a24]/50">
            <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between p-5 bg-[#0a0a0f] border border-[#2a2a3a] rounded-xl mb-6">
              <div class="mb-4 sm:mb-0">
                <h4 class="text-sm font-semibold text-slate-200">Habilitar domicilios propios</h4>
                <p class="text-xs text-slate-500 mt-1">¿Cuentas con mensajero o entregas localmente?</p>
              </div>
              <button type="button" @click="draft.hace_domicilios = !draft.hace_domicilios"
                :class="draft.hace_domicilios ? 'bg-orange-500' : 'bg-slate-700'"
                class="relative inline-flex h-6 w-11 flex-shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-orange-500 focus:ring-offset-2 focus:ring-offset-[#1a1a24]">
                <span aria-hidden="true"
                  :class="draft.hace_domicilios ? 'translate-x-5' : 'translate-x-0'"
                  class="pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out"></span>
              </button>
            </div>

            <Transition name="slide-down">
              <div v-if="draft.hace_domicilios" class="mb-8 p-5 bg-orange-500/5 border border-orange-500/20 rounded-xl">
                <label class="block text-xs font-medium text-orange-400/80 mb-2">Costo estándar del domicilio (COP)</label>
                <input v-model.number="draft.costo_domicilio" type="number" class="w-full sm:w-1/2 bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-2.5 text-sm transition-all duration-200 focus:outline-none focus:border-orange-500/70 focus:ring-2 focus:ring-orange-500/20 placeholder:text-slate-600 font-mono" placeholder="Ej: 10000" />
                <p class="text-[10px] text-slate-500 mt-2">Déjalo en 0 si ofreces envío gratis a nivel local.</p>
              </div>
            </Transition>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-2">
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Condiciones de Garantía</label>
                <textarea v-model="draft.politica_garantia" rows="4" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-3 text-sm transition-all duration-200 focus:outline-none focus:border-orange-500/70 focus:ring-2 focus:ring-orange-500/20 placeholder:text-slate-600 resize-none" placeholder="Ej: 3 meses por defectos de fábrica. No cubre humedad o golpes."></textarea>
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-400 mb-2">Política de Devoluciones</label>
                <textarea v-model="draft.politica_devolucion" rows="4" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-3 text-sm transition-all duration-200 focus:outline-none focus:border-orange-500/70 focus:ring-2 focus:ring-orange-500/20 placeholder:text-slate-600 resize-none" placeholder="Ej: Máximo 5 días hábiles. El producto debe estar sellado en su empaque original."></textarea>
              </div>
            </div>

            <div class="flex items-center justify-end gap-3 pt-8 border-t border-[#2a2a3a]/50">
              <button @click="cancelarEdicion('envios')" class="px-5 py-2.5 text-sm font-medium text-slate-400 hover:text-slate-200 hover:bg-white/5 rounded-xl transition-all duration-200">Cancelar</button>
              <button @click="guardarSeccion('envios')" :disabled="guardandoSeccion === 'envios'" class="px-6 py-2.5 rounded-xl text-sm font-semibold text-white bg-orange-600 hover:bg-orange-500 shadow-lg shadow-orange-900/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
                {{ guardandoSeccion === 'envios' ? 'Guardando...' : 'Guardar Logística' }}
              </button>
            </div>
          </div>
        </Transition>
      </section>

      <!-- ── CEREBRO ARTIFICIAL ──────────────────────────────────── -->
      <section class="group relative bg-[#13131a]/80 backdrop-blur-md border border-purple-500/30 rounded-2xl overflow-hidden shadow-[0_0_30px_rgba(168,85,247,0.05)] transition-all duration-300">
        <div class="px-8 py-6 border-b border-[#2a2a3a]/50 flex items-center justify-between bg-gradient-to-r from-purple-500/10 to-transparent">
          <div class="flex items-center gap-4">
            <span class="text-2xl drop-shadow-md animate-pulse">🤖</span>
            <div>
              <h2 class="text-base font-semibold text-slate-100">Cerebro Artificial</h2>
              <p class="text-xs text-purple-400 mt-0.5 font-medium">Personalidad y base de conocimiento de ventas</p>
            </div>
          </div>
          <button v-if="!editando.bot" @click="iniciarEdicion('bot')" class="px-4 py-2 text-xs font-medium text-purple-300 bg-purple-500/10 border border-purple-500/30 rounded-lg transition-all duration-200 hover:bg-purple-500 hover:text-white hover:border-purple-500 active:scale-95 shadow-sm shadow-purple-500/10">
            Entrenar Bot
          </button>
        </div>

        <Transition name="section-fade" mode="out-in">
          <div v-if="!editando.bot" key="view" class="p-8">
            <div class="flex flex-col lg:flex-row gap-10">
              <div class="w-full lg:w-1/3 space-y-8">
                <div>
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-3 block">Personalidad y Tono</label>
                  <div class="inline-flex items-center gap-2.5 px-4 py-2 bg-[#1a1a24] border border-[#2a2a3a] rounded-xl">
                    <span class="text-lg">{{ tonoActual?.icon }}</span>
                    <span class="text-sm font-medium text-slate-200">{{ tonoActual?.label || 'Tono estándar' }}</span>
                  </div>
                </div>
                <div>
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-3 block">Mensaje de Bienvenida Automático</label>
                  <div class="relative p-5 bg-[#1a1a24] border border-[#2a2a3a] rounded-2xl rounded-tl-none">
                    <div class="absolute -top-[1px] -left-2 w-4 h-4 bg-[#1a1a24] border-t border-l border-[#2a2a3a] transform -skew-x-12"></div>
                    <p class="text-sm text-slate-300 leading-relaxed italic relative z-10">
                      "{{ form.mensaje_bienvenida || '¡Hola! ¿En qué puedo ayudarte hoy?' }}"
                    </p>
                  </div>
                </div>
              </div>

              <div class="w-full lg:w-2/3">
                <div class="flex items-center justify-between mb-4">
                  <label class="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Preguntas Frecuentes Entrenadas ({{ faqs.length }})</label>
                </div>

                <div v-if="faqs.length" class="space-y-3 max-h-[350px] overflow-y-auto pr-2 custom-scroll">
                  <div v-for="(faq, i) in faqs" :key="i" class="p-4 bg-[#0a0a0f]/80 border border-[#2a2a3a] rounded-xl hover:border-purple-500/30 transition-colors duration-200">
                    <p class="text-sm font-semibold text-slate-200 mb-1.5 flex items-start gap-2">
                      <span class="text-slate-500 text-xs mt-0.5 font-bold">Q.</span> {{ faq.pregunta }}
                    </p>
                    <p class="text-sm text-slate-400 flex items-start gap-2">
                      <span class="text-purple-500/70 text-xs mt-0.5 font-bold">A.</span> <span class="leading-relaxed">{{ faq.respuesta }}</span>
                    </p>
                  </div>
                </div>

                <div v-else class="flex flex-col items-center justify-center p-10 bg-[#0a0a0f]/50 rounded-2xl border border-dashed border-[#2a2a3a]">
                  <div class="w-12 h-12 bg-[#1a1a24] rounded-full flex items-center justify-center mb-4 border border-[#2a2a3a]">
                    <span class="text-xl">📚</span>
                  </div>
                  <h3 class="text-sm font-semibold text-slate-200 mb-1">Tu bot aún no tiene conocimiento propio</h3>
                  <p class="text-xs text-slate-500 text-center max-w-xs leading-relaxed">Agrega las preguntas más comunes de tus clientes. Un bot bien entrenado cierra ventas más rápido.</p>
                </div>
              </div>
            </div>
          </div>

          <div v-else key="edit" class="p-8 bg-[#1a1a24]/50">
            <div class="mb-8">
              <label class="block text-xs font-medium text-slate-400 mb-4">Selecciona la voz de tu marca</label>
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <button v-for="t in TONOS" :key="t.value" @click="draft.tono_bot = t.value"
                  :class="[
                    'flex flex-col p-4 rounded-xl border text-left transition-all duration-200 outline-none',
                    draft.tono_bot === t.value
                      ? 'border-purple-500 bg-purple-500/10 shadow-[0_0_15px_rgba(168,85,247,0.1)]'
                      : 'border-[#2a2a3a] bg-[#0a0a0f] hover:border-slate-500/50 hover:bg-[#13131a]'
                  ]">
                  <span class="text-2xl mb-2">{{ t.icon }}</span>
                  <span class="text-sm font-semibold text-slate-200 mb-1">{{ t.label }}</span>
                  <span class="text-xs text-slate-500">{{ t.desc }}</span>
                </button>
              </div>
            </div>

            <div class="mb-8">
              <label class="block text-xs font-medium text-slate-400 mb-2">Mensaje de apertura (Saludo Inicial)</label>
              <textarea v-model="draft.mensaje_bienvenida" rows="2" class="w-full bg-[#0a0a0f] text-slate-200 border border-[#2a2a3a] rounded-xl px-4 py-3 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/70 focus:ring-2 focus:ring-purple-500/20 placeholder:text-slate-600 resize-none" placeholder="Ej: ¡Hola! Soy el asistente virtual de la tienda. ¿Qué producto buscas hoy?"></textarea>
            </div>

            <div>
              <div class="flex items-center justify-between mb-4 border-t border-[#2a2a3a]/50 pt-8">
                <div>
                  <h3 class="text-sm font-semibold text-slate-200">Base de Conocimiento (FAQ)</h3>
                  <p class="text-xs text-slate-500 mt-0.5">Enseña al bot a responder dudas comunes</p>
                </div>
                <button @click="agregarFaq" class="flex items-center gap-2 px-4 py-2 bg-[#2a2a3a] hover:bg-[#3f3f4e] text-slate-200 border border-[#3f3f4e] rounded-lg text-xs font-medium transition-all duration-200 active:scale-95 shadow-sm">
                  <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path></svg>
                  Añadir Par
                </button>
              </div>

              <div class="space-y-4">
                <div v-for="(faq, i) in draftFaqs" :key="i" class="relative group p-5 bg-[#0a0a0f] border border-[#2a2a3a] rounded-xl">
                  <button @click="draftFaqs.splice(i, 1)" class="absolute top-3 right-3 p-1.5 text-slate-600 hover:text-red-400 hover:bg-red-400/10 rounded-lg transition-colors duration-200" title="Eliminar pregunta">
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>
                  </button>
                  <div class="space-y-3 pr-8">
                    <div>
                      <input v-model="faq.pregunta" class="w-full bg-transparent text-slate-200 border-b border-[#2a2a3a] focus:border-purple-500 px-0 py-1.5 text-sm transition-all duration-200 focus:outline-none placeholder:text-slate-600" placeholder="Pregunta que hace el cliente (Ej: ¿Hacen envíos a todo el país?)" />
                    </div>
                    <div>
                      <textarea v-model="faq.respuesta" rows="2" class="w-full bg-[#13131a] text-slate-300 border border-[#2a2a3a] rounded-lg px-3 py-2 text-sm transition-all duration-200 focus:outline-none focus:border-purple-500/50 placeholder:text-slate-600 resize-none mt-1" placeholder="Respuesta exacta que dará el bot..."></textarea>
                    </div>
                  </div>
                </div>

                <div v-if="draftFaqs.length === 0" class="text-center py-8 border border-dashed border-[#2a2a3a] rounded-xl bg-[#0a0a0f]/30">
                  <p class="text-sm text-slate-500 font-medium">No has añadido preguntas para entrenar al bot aún.</p>
                </div>
              </div>
            </div>

            <div class="flex items-center justify-end gap-3 pt-8 mt-6 border-t border-[#2a2a3a]/50">
              <button @click="cancelarEdicion('bot')" class="px-5 py-2.5 text-sm font-medium text-slate-400 hover:text-slate-200 hover:bg-white/5 rounded-xl transition-all duration-200">Cancelar</button>
              <button @click="guardarSeccion('bot')" :disabled="guardandoSeccion === 'bot'" class="px-6 py-2.5 rounded-xl text-sm font-semibold text-white bg-purple-600 hover:bg-purple-500 shadow-lg shadow-purple-900/20 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed">
                {{ guardandoSeccion === 'bot' ? 'Entrenando y Guardando...' : 'Guardar y Activar Cerebro' }}
              </button>
            </div>
          </div>
        </Transition>
      </section>

    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../../api/index'

const METODOS_PAGO = [
  { campo: 'acepta_nequi',          label: 'Nequi',         icon: '💚' },
  { campo: 'acepta_daviplata',      label: 'Daviplata',     icon: '🟣' },
  { campo: 'acepta_transferencia',  label: 'Transferencia', icon: '🏦' },
  { campo: 'acepta_efectivo',       label: 'Efectivo',      icon: '💵' },
  { campo: 'acepta_credito',        label: 'Crédito',       icon: '💳' },
]

const TONOS = [
  { value: 'formal',   icon: '🎩', label: 'Formal',       desc: 'Respetuoso y profesional' },
  { value: 'casual',   icon: '😎', label: 'Casual',       desc: 'Cercano y cotidiano'       },
  { value: 'amigable', icon: '🤗', label: 'Muy amigable', desc: 'Con emojis y entusiasmo'   },
]

const CAMPOS = {
  basica:    ['nombre_negocio', 'descripcion', 'modalidad', 'telefono', 'whatsapp', 'instagram_url', 'facebook_url'],
  ubicacion: ['ciudad', 'barrio', 'direccion', 'horario_atencion'],
  pagos:     ['acepta_nequi', 'acepta_daviplata', 'acepta_transferencia', 'acepta_efectivo', 'acepta_credito'],
  envios:    ['hace_domicilios', 'costo_domicilio', 'politica_garantia', 'politica_devolucion'],
  bot:       ['tono_bot', 'mensaje_bienvenida'],
}

const BOOL_FIELDS = new Set(['acepta_nequi', 'acepta_daviplata', 'acepta_transferencia', 'acepta_efectivo', 'acepta_credito', 'hace_domicilios'])

const cargando         = ref(true)
const perfilExiste     = ref(false)
const guardandoSeccion = ref(null)
const editando = ref({ basica: false, ubicacion: false, pagos: false, envios: false, bot: false })

const form = ref({
  nombre_negocio:       '',
  descripcion:          '',
  modalidad:            'ambas',
  telefono:             '',
  whatsapp:             '',
  instagram_url:        '',
  facebook_url:         '',
  ciudad:               '',
  barrio:               '',
  direccion:            '',
  horario_atencion:     '',
  acepta_nequi:         false,
  acepta_daviplata:     false,
  acepta_transferencia: false,
  acepta_efectivo:      true,
  acepta_credito:       false,
  otros_metodos_pago:   '',
  hace_domicilios:      false,
  costo_domicilio:      null,
  politica_garantia:    '',
  politica_devolucion:  '',
  tono_bot:             'amigable',
  mensaje_bienvenida:   '',
})

const faqs      = ref([])
const draft     = ref({})
const draftFaqs = ref([])

// Medios de pago personalizados
const EMOJIS_PAGO = ['💳', '🏦', '💵', '📱', '💰', '🤝', '🏧']
const mediosPersonalizados     = ref([])  // [{emoji, nombre}, ...]
const draftMediosPersonalizados = ref([])
const nuevoMedio = ref({ emoji: '💳', nombre: '' })
const showEmojiPicker = ref(false)
const errorNuevoMedio = ref('')

function agregarMedioPersonalizado() {
  const nombre = nuevoMedio.value.nombre.trim()
  if (!nombre) { errorNuevoMedio.value = 'El nombre es requerido'; return }
  if (nombre.length > 30) { errorNuevoMedio.value = 'Máximo 30 caracteres'; return }
  if (draftMediosPersonalizados.value.length >= 6) { errorNuevoMedio.value = 'Máximo 6 medios personalizados'; return }
  draftMediosPersonalizados.value.push({ emoji: nuevoMedio.value.emoji, nombre })
  nuevoMedio.value = { emoji: '💳', nombre: '' }
  errorNuevoMedio.value = ''
  showEmojiPicker.value = false
}

const metodosActivos = computed(() => METODOS_PAGO.filter(m => form.value[m.campo]))
const tonoActual     = computed(() => TONOS.find(t => t.value === form.value.tono_bot))

function formatCOP(n) {
  if (!n) return '$0'
  return new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', maximumFractionDigits: 0 }).format(n)
}

onMounted(async () => {
  try {
    const res = await api.get('/perfil/')
    perfilExiste.value = true
    const d = res.data
    Object.keys(form.value).forEach(k => {
      if (d[k] === undefined || d[k] === null) return
      form.value[k] = BOOL_FIELDS.has(k) ? Boolean(d[k]) : d[k]
    })
    if (d.modalidad) form.value.modalidad = typeof d.modalidad === 'object' ? d.modalidad.value : d.modalidad
    if (d.tono_bot)  form.value.tono_bot  = typeof d.tono_bot  === 'object' ? d.tono_bot.value  : d.tono_bot
    if (d.preguntas_frecuentes) {
      try { faqs.value = JSON.parse(d.preguntas_frecuentes) } catch { faqs.value = [] }
    }
    if (d.otros_metodos_pago) {
      try {
        const parsed = JSON.parse(d.otros_metodos_pago)
        if (Array.isArray(parsed)) mediosPersonalizados.value = parsed
      } catch { mediosPersonalizados.value = [] }
    }
  } catch (e) {
    if (e.response?.status !== 404) console.error(e)
  } finally {
    cargando.value = false
  }
})

function iniciarEdicion(seccion) {
  Object.keys(editando.value).forEach(k => { editando.value[k] = false })
  draft.value = {}
  CAMPOS[seccion].forEach(k => { draft.value[k] = form.value[k] })
  if (seccion === 'bot') { draftFaqs.value = faqs.value.map(f => ({ ...f })) }
  if (seccion === 'pagos') { draftMediosPersonalizados.value = mediosPersonalizados.value.map(m => ({ ...m })) }
  editando.value[seccion] = true
}

function cancelarEdicion(seccion) {
  editando.value[seccion] = false
  draft.value = {}
  if (seccion === 'bot') draftFaqs.value = []
  if (seccion === 'pagos') { draftMediosPersonalizados.value = []; nuevoMedio.value = { emoji: '💳', nombre: '' }; errorNuevoMedio.value = ''; showEmojiPicker.value = false }
}

async function guardarSeccion(seccion) {
  guardandoSeccion.value = seccion
  try {
    const payload = {}
    CAMPOS[seccion].forEach(k => { payload[k] = draft.value[k] })
    if (seccion === 'envios') payload.costo_domicilio = payload.costo_domicilio || null
    if (seccion === 'bot') payload.preguntas_frecuentes = draftFaqs.value.length ? JSON.stringify(draftFaqs.value) : null
    if (seccion === 'pagos') payload.otros_metodos_pago = draftMediosPersonalizados.value.length ? JSON.stringify(draftMediosPersonalizados.value) : null

    if (perfilExiste.value) await api.put('/perfil/', payload)
    else { await api.post('/perfil/', payload); perfilExiste.value = true }

    CAMPOS[seccion].forEach(k => { form.value[k] = draft.value[k] })
    if (seccion === 'bot') faqs.value = draftFaqs.value.map(f => ({ ...f }))
    if (seccion === 'pagos') { mediosPersonalizados.value = draftMediosPersonalizados.value.map(m => ({ ...m })); draftMediosPersonalizados.value = [] }
    editando.value[seccion] = false
  } catch (e) {
    console.error(e)
  } finally {
    guardandoSeccion.value = null
  }
}

function agregarFaq() { draftFaqs.value.push({ pregunta: '', respuesta: '' }) }
</script>

<style scoped>
.custom-scroll::-webkit-scrollbar { width: 6px; }
.custom-scroll::-webkit-scrollbar-track { background: transparent; }
.custom-scroll::-webkit-scrollbar-thumb { background: #2a2a3a; border-radius: 10px; }
.custom-scroll::-webkit-scrollbar-thumb:hover { background: #3f3f4e; }

.section-fade-enter-active, .section-fade-leave-active { transition: all 0.25s ease-out; }
.section-fade-enter-from { opacity: 0; transform: translateY(10px); }
.section-fade-leave-to { opacity: 0; transform: translateY(-10px); }

.slide-down-enter-active, .slide-down-leave-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}
.slide-down-enter-from, .slide-down-leave-to {
  opacity: 0; max-height: 0; margin-top: 0; margin-bottom: 0; padding-top: 0; padding-bottom: 0;
}
.slide-down-enter-to, .slide-down-leave-from {
  opacity: 1; max-height: 200px;
}
</style>
