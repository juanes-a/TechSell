<template>
  <div class="min-h-screen bg-gray-950 text-white">

    <!-- NAV -->
    <nav class="flex items-center justify-between px-8 py-5 border-b border-gray-800/60">
      <div class="text-2xl font-bold tracking-tight">
        Tech<span class="text-purple-400">Sell</span>
      </div>
      <router-link
        to="/login"
        class="px-5 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-sm font-semibold transition-colors"
      >
        Iniciar sesión
      </router-link>
    </nav>

    <!-- HERO -->
    <section class="flex flex-col items-center text-center px-6 pt-24 pb-20">
      <span class="px-4 py-1.5 rounded-full bg-purple-500/15 border border-purple-500/30 text-purple-400 text-xs font-semibold uppercase tracking-widest mb-8">
        Automatización de ventas con IA
      </span>

      <h1 class="text-5xl sm:text-6xl font-extrabold leading-tight max-w-3xl mb-6">
        Vende más tecnología en
        <span class="bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">
          Facebook e Instagram
        </span>
      </h1>

      <p class="text-gray-400 text-lg max-w-xl mb-10 leading-relaxed">
        TechSell genera publicaciones con IA, responde a tus clientes automáticamente
        y re-publica tu inventario para mantenerte siempre activo.
      </p>

      <router-link
        to="/login"
        class="px-8 py-3.5 rounded-2xl bg-purple-600 hover:bg-purple-500 font-bold text-base transition-colors shadow-lg shadow-purple-900/40"
      >
        Iniciar sesión →
      </router-link>
    </section>

    <!-- FEATURES -->
    <section class="px-6 pb-24 max-w-5xl mx-auto">
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-6">

        <div class="bg-gray-900 border border-gray-800 rounded-2xl p-6 hover:border-purple-700/50 transition-colors">
          <div class="text-4xl mb-4">✨</div>
          <h3 class="text-white font-bold text-lg mb-2">Publicaciones con IA</h3>
          <p class="text-gray-400 text-sm leading-relaxed">
            Convierte las especificaciones técnicas de tu producto en una publicación
            atractiva para Facebook o Instagram con un solo clic.
          </p>
        </div>

        <div class="bg-gray-900 border border-gray-800 rounded-2xl p-6 hover:border-purple-700/50 transition-colors">
          <div class="text-4xl mb-4">🤖</div>
          <h3 class="text-white font-bold text-lg mb-2">Bot de respuestas</h3>
          <p class="text-gray-400 text-sm leading-relaxed">
            Responde consultas de clientes automáticamente con contexto del producto.
            Detecta intención de compra y te avisa cuando requiere atención humana.
          </p>
        </div>

        <div class="bg-gray-900 border border-gray-800 rounded-2xl p-6 hover:border-purple-700/50 transition-colors">
          <div class="text-4xl mb-4">🔄</div>
          <h3 class="text-white font-bold text-lg mb-2">Re-publicación automática</h3>
          <p class="text-gray-400 text-sm leading-relaxed">
            Las publicaciones con más de 7 días se re-generan con texto fresco
            cada 24 horas, manteniendo tu inventario siempre visible.
          </p>
        </div>

      </div>
    </section>

    <!-- HOW IT WORKS -->
    <section class="px-6 pb-28 max-w-3xl mx-auto text-center">
      <h2 class="text-2xl font-bold mb-12 text-gray-200">Cómo funciona</h2>
      <div class="flex flex-col sm:flex-row items-center justify-center gap-4">

        <div class="flex flex-col items-center gap-2 flex-1">
          <div class="w-12 h-12 rounded-2xl bg-purple-500/20 border border-purple-500/30 flex items-center justify-center text-purple-400 font-bold text-lg">1</div>
          <p class="text-gray-300 text-sm font-medium">Agrega tu producto</p>
          <p class="text-gray-500 text-xs">Nombre, precio, specs y fotos</p>
        </div>

        <div class="text-gray-700 text-2xl hidden sm:block">→</div>

        <div class="flex flex-col items-center gap-2 flex-1">
          <div class="w-12 h-12 rounded-2xl bg-purple-500/20 border border-purple-500/30 flex items-center justify-center text-purple-400 font-bold text-lg">2</div>
          <p class="text-gray-300 text-sm font-medium">Genera la publicación</p>
          <p class="text-gray-500 text-xs">La IA redacta el texto por ti</p>
        </div>

        <div class="text-gray-700 text-2xl hidden sm:block">→</div>

        <div class="flex flex-col items-center gap-2 flex-1">
          <div class="w-12 h-12 rounded-2xl bg-purple-500/20 border border-purple-500/30 flex items-center justify-center text-purple-400 font-bold text-lg">3</div>
          <p class="text-gray-300 text-sm font-medium">Vende más</p>
          <p class="text-gray-500 text-xs">El bot atiende, tú cierras</p>
        </div>
      </div>
    </section>

    <!-- FOOTER -->
    <footer class="border-t border-gray-800 px-8 py-6 flex items-center justify-between text-gray-600 text-sm">
      <span>Tech<span class="text-purple-500">Sell</span></span>
      <span>Sistema de automatización de ventas · Soacha / Bogotá</span>
    </footer>

  </div>
</template>
