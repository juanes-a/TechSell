# TechSell Design System

Tailwind CSS v4 · Dark theme · Purple accent

---

## Colores de fondo

```
bg-gray-900          — fondo global de la app
bg-gray-800          — sidebar, panels secundarios
bg-[#1e293b]         — cards, modales, filas de tabla
bg-[#0f172a]         — inputs, zonas de código, fondos profundos
```

## Colores de texto

```
text-white           — títulos, contenido principal
text-gray-400        — subtítulos, texto de apoyo
text-gray-500        — metadatos, contadores, hints
text-slate-400/500   — equivalente semántico a gray-400/500
```

## Bordes

```
border-gray-700      — bordes de contenedores y cards
border-[#334155]     — bordes alternativos (slate-700)
border-gray-600      — bordes de inputs y controles
```

## Acento purple

```
bg-purple-600 hover:bg-purple-700   — botón primario
bg-purple-500/20                     — fondo translúcido suave
bg-purple-700/10                     — fondo muy suave (hover states)
text-purple-400                      — labels, íconos de acento
text-purple-500                      — texto de acento más fuerte
rgba(168,85,247,0.15)                — sombras con acento (#a855f7)
from-purple-500 to-pink-500          — gradiente de avatar/logo
```

---

## Tipografía

| Uso | Clases |
|-----|--------|
| Título de página | `text-2xl font-bold text-white` |
| Título de sección | `text-lg font-bold text-white` |
| Título de modal | `text-lg font-bold text-white` |
| Subtítulo / label | `text-sm font-semibold text-purple-400 uppercase tracking-wider` |
| Cuerpo | `text-sm text-gray-400` |
| Metadata / hints | `text-xs text-gray-500` |
| Texto truncado | `truncate` o `line-clamp-2` |

---

## Componentes comunes

### Card

```html
<div class="bg-[#1e293b] border border-[#334155] rounded-xl overflow-hidden
            transition-all duration-300 hover:scale-[1.02]
            hover:shadow-[0_0_28px_rgba(168,85,247,0.25)]">
```

### Botón primario

```html
<button class="px-5 py-2 text-sm font-semibold text-white rounded-xl
               bg-purple-600 hover:bg-purple-700 transition-colors
               disabled:opacity-50 disabled:cursor-not-allowed">
```

### Botón secundario

```html
<button class="px-4 py-2 text-sm text-gray-300 rounded-xl
               bg-gray-700 hover:bg-gray-600 transition-colors">
```

### Input / Textarea

```html
<input class="w-full text-sm text-white rounded-xl px-4 py-2
              border border-gray-600 focus:outline-none focus:border-purple-500
              bg-[#0f172a] transition-colors" />
```

### Badge de estado

```html
<span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full
             text-xs font-semibold border"
      :class="{
        'bg-green-500/20 text-green-400 border-green-500/30': estado === 'publicado',
        'bg-yellow-500/20 text-yellow-400 border-yellow-500/30': estado === 'programada',
        'bg-purple-500/20 text-purple-400 border-purple-500/30': estado === 'lista',
        'bg-gray-500/20 text-gray-400 border-gray-500/30': estado === 'borrador',
        'bg-red-500/20 text-red-400 border-red-500/30': estado === 'error',
      }">
  <!-- pulsing dot para estados en proceso -->
  <span class="w-1.5 h-1.5 rounded-full bg-current animate-pulse"></span>
  {{ label }}
</span>
```

### Modal (overlay + contenedor)

```html
<div class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
  <div class="bg-[#1e293b] border border-gray-700 rounded-2xl
              w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6
              shadow-2xl">
```

### Sidebar nav link

```html
<router-link class="flex items-center gap-3 px-3 py-2 rounded-xl
                    text-sm font-medium transition-colors"
             :class="isActive
               ? 'bg-purple-600 text-white'
               : 'text-gray-400 hover:bg-gray-700 hover:text-white'">
```

---

## Spacing

```
p-6, p-8          — padding de secciones y modales
p-4, p-3          — padding de cards y listas
gap-4, gap-3      — spacing entre elementos flex/grid
mb-3, mt-2        — márgenes verticales
space-y-6         — separación entre secciones mayores
rounded-2xl       — cards y modales
rounded-xl        — botones, inputs, badges
rounded-lg        — elementos menores
```

## Grid responsive

```html
<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
```

---

## Animaciones y transiciones

### Duraciones estándar
```
duration-200    — hover states rápidos
duration-300    — transiciones de cards y modales
duration-500    — animaciones largas
```

### Toast / notificaciones (CSS scoped)
```css
.toast-enter-active { transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1); }
.toast-leave-active  { transition: all 0.22s ease; }
.toast-enter-from    { opacity: 0; transform: translateX(100%) scale(0.9); }
.toast-leave-to      { opacity: 0; transform: translateX(60%) scale(0.95); }
```

### Progress bar animada
```css
@keyframes progress-shrink {
  from { transform: scaleX(1); }
  to   { transform: scaleX(0); }
}
```

### Clases utilitarias de animación
```
animate-pulse   — badge de estado en proceso
animate-spin    — spinner de carga
```

---

## Convenciones de nombre en TechSell

- Texto de la marca: `Tech<span class="text-purple-400">Sell</span>`
- Emoji decorativos en títulos de vistas (ej: `✏️ Editar Publicación`)
- Labels de sección en `uppercase tracking-wider text-purple-400`
