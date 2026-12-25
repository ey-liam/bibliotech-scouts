# DESIGN.md — Sistema de Diseño de BiblioTech Scout

Memoria viva del sistema visual y de interacción de **BiblioTech Scout** (Web/PWA iOS y App Android Capacitor). Toda nueva vista, componente, formulario o ajuste visual debe respetar este documento para evitar deriva estética o patrones genéricos.

---

## 1. Identidad y Principios No Negociables

1. **Identidad Scout ASMAC auténtica:** estético, cálido, editorial y práctico (línea *Scout Zine* moderna). Nunca reemplazar la identidad por plantillas genéricas grises o estética corporativa fría.
2. **Cero emojis en toda la plataforma:** prohibidos en HTML, CSS, JS, JSON, botones, badges, alertas, documentación y mensajes de error. Toda iconografía debe ser **SVG vectorial limpio** (`stroke="currentColor"`, `stroke-width="2"`, `aria-hidden="true"`).
3. **Práctico para novatos, profundo para expertos:** cada espacio muestra primero la acción más común de forma limpia y deja filtros avanzados, subcategorías, metadatos y normativa detallada accesibles en un toque (plegables o en sub-pestañas), sin saturar la pantalla inicial.
4. **Mobile-first real (390x844) y escritorio amplio (1440x900):** todo botón interactivo debe ofrecer zona táctil cómoda (`>= 40px`, ideal `44px`), sin texto recortado ni desbordamiento horizontal (`overflow-x: hidden` nunca se usa como excusa para cortar controles).
5. **Paridad Claro / Modo oscuro:** todo elemento nuevo debe definir estilos tanto para modo claro por defecto como para `html[data-camp-mode="true"]` con contraste legible (`>= 4.5:1` en texto normal y `>= 3:1` en controles). Se activa o desactiva automáticamente según `prefers-color-scheme: dark` del PC, celular o navegador y también mediante el botón manual en la cabecera (escritorio y móvil).

---

## 2. Tokens Reales de Color y Superficie (`src/styles.css`)

### Modo Claro (Base *Scout Zine*)
- **Fondo de página (`--paper` / `--bg-page`):** `#fbfaf7` (tinte cálido con gradientes radiales muy suaves)
- **Superficie elevada (`--surface` / `--bg-surface`):** `#ffffff`
- **Superficie secundaria (`--paper-2` / `--bg-subtle`):** `#f4f2ec`
- **Texto principal (`--ink` / `--text-main`):** `#101828`
- **Texto secundario (`--ink-soft` / `--text-secondary`):** `#475467`
- **Texto atenuado (`--text-muted`):** `#667085`
- **Bordes suaves / fuertes (`--line` / `--line-strong`):** `#e7e3d9` / `#d6d0c2`

### Paleta Scout y Acentos Semánticos
- **Morado Scout principal (`--brand`):** `#5b21b6` en modo claro / `#7c3aed` en modo oscuro (sólido institucional, sin gradientes neón sobre cada pestaña)
- **Azul Scout (`--blue` / `--scout-blue`):** `#0ea5e9` / `#0096c7`
- **Verde (`--green`):** `#16a34a` (estados válidos, offline listo, Manada/Naturaleza)
- **Amarillo / Oro (`--yellow` / `--scout-gold`):** `#facc15` / `#ffb703` (destacados, badges `SCOUT`, Centenario)
- **Coral / Naranja (`--coral` / `--scout-orange`):** `#f97316` / `#ea580c` (avisos, Caminantes/Fogata)
- **Rojo (`--scout-red`):** `#e63946` (reportes, alertas críticas, Rover/Emergencias)

### Modo oscuro (`html[data-camp-mode="true"]`)
- **Superficies elevadas (`html[data-camp-mode="true"]`):** `#0d1017` fondo base / `#151a24` tarjetas / `#1d2433` relleno sutil
- **Bordes:** `rgba(148, 163, 184, 0.16)` y `0.30` (sutiles, sin marcos blancos chillones)
- **Texto principal / secundario:** `#f8fafc` / `#cbd5e1`
- **Estado activo:** `#7c3aed` con texto `#ffffff` de alto contraste y riel contenedor `--bg-subtle`
- **Regla anti-regresión de especificidad CSS:** todo selector claro con estado compuesto (`.bt-axis-card.is-salud.is-active`, `.bt-wizard-pill.is-active`, etc.) debe tener su contraparte `html[data-camp-mode="true"]` con especificidad igual o mayor para que ningún fondo quede blanco con texto claro. Nunca usar `[data-theme="dark"]`; siempre usar `html[data-camp-mode="true"]`.

---

## 3. Tipografía, Radios y Elevación

- **Títulos (`h1`–`h4`):** `'Outfit', sans-serif`, `line-height: 1.2`, `letter-spacing: -0.02em`, pesos `700–900`.
- **Cuerpo y controles:** `'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif`, `line-height: 1.6`.
- **Escala de radios:**
  - `--radius-sm: 12px` (inputs, botones compactos, cajones)
  - `--radius-md: 18px` (tarjetas de contenido, paneles)
  - `--radius-lg: 24px` (contenedores principales, modales)
  - `--radius-xl: 32px` (tarjetas destacadas/hero)
  - `999px` (píldoras de filtro, segmented controls, badges)
- **Curva de movimiento:** `--spring: cubic-bezier(0.22, 1, 0.36, 1)`. Respetar cambios de espacio instantáneos (`window.scrollTo({ top: 0, behavior: "instant" })`) para evitar saltos visuales en blanco.
- **Anti-patrones prohibidos:**
  - No anidar tarjetas con borde grueso y sombra dentro de otras tarjetas con borde y sombra (máximo 2 niveles de superficie).
  - No poner texto gris apagado sobre fondos con color o gradiente.
  - No duplicar botones con la misma acción en la misma pantalla ni rebotar desde otro espacio a Biblioteca si ya existe el dock/navbar.
  - No usar `overflow-x` oculto sobre controles de ancho fijo que recorten texto en `390px`.
  - No encimar elementos `position: fixed` sobre `#unifiedBottomDock`: en `<= 960px`, los flotantes (`.bt-fab` a la izquierda y `#floatingQuickBar` solo con `↑` a la derecha) van a `bottom: calc(92px + env(safe-area-inset-bottom, 0px))` sin animación vertical `translateY`, los toasts a `96px`, el banner offline a `144px` y el pie de página reserva `padding-bottom: calc(112px + env(safe-area-inset-bottom, 0px))`.

---

## 4. Arquitectura `v11.1.0`: 8 Espacios Principales Independientes + Controles Unificados

- **8 Espacios principales en cabecera (`.desktop-quick-nav`):** `Inicio`, `Guía`, `Biblioteca`, `Ejes Temáticos`, `Skills`, `Editor de archivos`, `Agentes de Cambio`, `La Fogata`, más botón de Modo oscuro, Guardados, Ajustes y `Menú` (`#navegacion-principal`).
- **Apartados secundarios en Menú (`#navegacion-principal`):** agrupa `Descarga` (`data-bt-view="descarga"`), `¿Qué es BiblioTech?` (`data-bt-view="acerca"`), `Guía de bienvenida y QR` y `Reportar error o bug`. Los enlaces heredados (`comunidad`, `foro`, `app`) permanecen compatibles vía alias en `btSwitchView()`.
- **Sistema único de controles (v11.1.0):**
  - **3 variantes canónicas de botón:** `.bt-btn--primary`, `.bt-btn--secondary` y `.bt-btn--ghost` (más `.bt-icon-btn` cuadrada para barra superior).
  - **1 sistema unificado de pestañas (`.bt-tabs`):** riel segmentado limpio con relleno `--bg-subtle`, borde `--border-subtle` y botón activo sólido (`--brand`) de alto contraste en claro y `html[data-camp-mode="true"]`.
  - **1 patrón de cajones plegables (`.bt-disclosure`):** filtros de Buscador (`#btTopicsDisclosure`), Biblioteca (`#btLibFiltersDisclosure`), Catálogo (`#btCatFiltersDisclosure`), Hashtags de La Fogata (`#btForumTagsDisclosure`), los 4 laboratorios PJOS (`#btLabSaludDetails`, `#btLabSmartDetails`, `#btLabAmbienteDetails`, `#btLabPazDetails`), Asistente/Progresión/Bóveda en Editor y Silbato/Fogatas/Reto en Skills.
- **Guía (`guia`):** sub-barra `#btGuideSubnav` con 4 pestañas (`Secciones`, `Temas frecuentes`, `Trámites y portales`, `Vigencia documental`). Cada panel carga bajo demanda sin bloquear el cambio de vista.
- **Ejes Temáticos (`ejes` / `#ejes-pjos`):** espacio independiente con los 4 ejes en su color semántico real (`salud` azul/cian `#0284c7`, `habilidades` naranja `#ea580c`, `ambiente` verde `#16a34a`, `paz` rosa/magenta `#db2777`) y sus 4 laboratorios bajo `.bt-disclosure`.
- **Skills (`skills`):** consolidado en **5 pestañas** 100% offline (`Claves y silbato`, `Nudos y amarres`, `Mochila`, `Orientación y campismo`, `Botiquín y práctica`) con 20 claves interactivas, Silbato ASMAC en `#btWhistleDisclosure`, 10 nudos y amarres SVG reales `280x150` con capas de cruce (`strand` + `over`), mochila anatómica SVG con cargas exactas, Brújula/Pistas/Fogatas y Botiquín/Reto.
- **Agentes de Cambio (`agentes` / `#agentes`) y La Fogata (`fogata` / `#foro`):** espacios principales independientes accesibles directo desde barra superior, Menú y el Hub de Inicio.
- **Modal de Novedades (`#whatsNewModal`):** se muestra automáticamente tras cada actualización de versión (`bt_last_seen_version_v1`) a quienes ya vieron la Bienvenida, organizado en bloques visuales (`Añadido`, `Mejorado`, `Cambiado y corregido`, `Eliminado`).
- **Dock inferior móvil (`#unifiedBottomDock`):** exactamente **5 botones** equilibrados (`Inicio`, `Biblioteca`, `Guía`, `Archivos`, `Guardados` manteniendo `#dockBtnSaved` para Capacitor Android) con `flex: 1 1 0; min-width: 0`. Ajustes vive limpio en `#btnHeaderSettings` de la cabecera.
- **Controles de sub-vista:**
  - Biblioteca (`#btLibraryModeBar`): segmented control corto (`Estantes (883)` / `Catálogo y Filtros`) + paginación uniforme de **12 archivos por defecto** y carga progresiva `+12`. Filters y subcategorías viven plegados al primer vistazo.
  - Guía Scout (`#btGuideSubnav`): píldoras desplazables en 1 línea (`Secciones y Guía`, `Ejes Temáticos`, `Trámites y Portales`, `Cambios PJOS`) con acordeones `<details class="bt-acc-card">` desplegados por defecto y contraíbles.

---

## 5. Estándar del Lector y Herramientas Productivas

- **Sistema unificado de controles, superficies y rendimiento baja gama (v9.7.0):**
  - Todos los `<button>`, `<input>`, `<select>` y `<textarea>` usan `Plus Jakarta Sans`; todos los títulos de sección usan `Outfit` con escala fluida única `clamp(1.72rem, 2.85vw, 2.38rem)`.
  - Botones primarios y píldoras activas usan el mismo gradiente de marca (`linear-gradient(135deg, #6d28d9 0%, #4f46e5 52%, #0284c7 100%)`), radio uniforme (`12px` botones, `999px` píldoras, `18px–20px` tarjetas, `24px` contenedores y fotografías destacadas), contornos finos `1px` y transición ligera GPU-only (`transform`, `opacity`, `background-color`, `border-color`, `box-shadow` en `0.18s cubic-bezier(0.22, 1, 0.36, 1)`).
  - **Optimización para dispositivos de baja gama sin pérdida de calidad en assets:** cero animaciones infinitas de fondo (sin cubos 3D, sin filtros SVG `feDropShadow` sobre viewBoxes gigantes, sin `backdrop-filter` pesado sobre tarjetas con scroll), `content-visibility: auto` + `contain: layout style` en cuadrículas largas y detección adaptativa `html[data-bt-perf="lite"]` (`deviceMemory <= 4`, `hardwareConcurrency <= 4`, `saveData` o `prefers-reduced-motion`).
  - **Encuadre editorial de fotografías:** marcos limpios con `border-radius: 20px–24px`, anillo interior sutil `1px`, scrim de contraste donde existe texto encima y micro-zoom `scale(1.02)` en escritorio sin recortes poligonales deformantes ni compresión de imágenes.
- **Web/iOS (`#docModal.bt-reader-v2`):**
  - Cabecera en 1 sola fila compacta con título (máximo 2 líneas), botón `Info` plegable (`#btnToggleDocInfo` con descripción, fecha RECME, ODS y etiquetas), guardado, reporte y cerrar.
  - Metadatos y etiquetas viven dentro del cajón `#modalDocInfoDrawer` (cerrado por defecto) y nunca compiten con `#modalFieldNoteBox` (cierre mutuo).
  - Barra unificada (`.bt-reader-unified-bar`) arriba en escritorio y **al pie del modal en móvil (`<= 768px`)** respetando `env(safe-area-inset-bottom)`.
  - **Visor PDF interactivo por página con streaming HTTP 206 (`.bt-pdfjs-stage` / `.pdf-quick-bar-interactive`):** para todos los PDFs pesados o alojados en GitHub Releases (`50 MB` a `300+ MB`, sin el límite de `25 MB` de Google Docs Viewer) y en navegadores móviles, renderiza cada página bajo demanda en `<canvas>` de alta definición mediante peticiones de rango (`256 KB` por bloque a través de Cloudflare Worker `v2.1`), mostrando de inmediato la portada real y controles de página (`Anterior`, `Pág. X / N`, `Siguiente`, zoom `- / 100% / +`, `Visor Nativo`, `Abrir en pestaña` y `Texto`), además de la barra de **Preguntas relacionadas con este documento** con botón `Otras preguntas`.
- **App Android nativa (`#bt-pdf-viewer`):**
  - Controles esenciales siempre a mano: volver, título, salto a página `#`, zoom, Guardar (`bt_saved_docs`), Notas (`bt_note_<id>`), Reportar y descarga/abrir externo.
  - Modo lectura inmersivo (`.is-immersive`) alternado con toque simple en el centro de la página.
- **Editor de Archivos (Espacio `formatos`):**
  - Conmutación entre vistas y sub-vistas mediante entrada GPU ligera (`btPaneReveal` `180ms cubic-bezier(0.22, 1, 0.36, 1)` solo con `opacity` + `translate3d`, desactivada en `html[data-bt-perf="lite"]` y `prefers-reduced-motion: reduce`), fondo difuminado de cajón `#navBackdrop` animado y sincronización exacta de estado `.active` / `aria-current` en la barra superior, `#navegacion-principal` y dock móvil.
  - Barra de visor `#docModal` incluye el botón contextual **`Llenar en Editor`** (`#modalFillInEditorBtn`) únicamente cuando el documento abierto corresponde a una de las **16 plantillas editables**, enlazando directo a `#editor-formatos` (con barra de filtro rápido `#btEditorFormatFilterBar`).
  - Herramienta profesional limpia 100% local y offline sobre los **16 formatos oficiales editables** (Ficha de Salud 2 hojas, Permiso JL304, P1.0.1, P2.1, FES P5.1, Cédula SMART P6.2, Programa P6.3, Acta P6.4, Mundo Mejor P8.1/P8.3/P8.7, Insignias Finales P9.1–P9.4 y Vales NO 3), con autollenado de perfil local, firma digital multifirmante (Tutor/Titular en Salud, Padre/Madre en JL304, Sección/Grupo en P8/P9, tinta azul oficial o negra, recorte automático de trazo e imagen transparente), borradores y exportación directa a PDF/PNG/Impresión.

---

## 6. Estándar Visual `v11.3.0`: Identidad, Nudos HD, Agentes de Cambio y Animaciones por Modo

- **Portada e identidad (`#inicio` + `#btWorkspaceHub`):** título explícito **BiblioTech Scout** con distintivo `.hero-byliam-tag` (**by Liam**), aurora sutil GPU en Modo Estándar y cintillo angular `.bt-tools-diagonal-badge` en el panel de accesos junto con listón `.bt-ws-adc-ribbon` usando `img/adc/logo.png`. Sin subtítulos ni leyendas redundantes (`"respuestas verificadas"`, `"referencia documental"`).
- **Sistema de botones y pestañas:** botones primarios con gradiente Scout vibrante + destello al pasar el cursor; botones secundarios y `.bt-open-template-btn` con tinte lavanda/morado legible (sin aspecto gris apagado); píldoras ASMAC y World Scouting en el pie (`.logo-asmac-pill`, `.logo-wosm-pill`) con elevación y brillo animado en Modo Estándar. En `html[data-bt-perf="lite"]` y `prefers-reduced-motion: reduce`, toda animación y transición se desactiva.
- **Skills — Cabuyería HD (`img/knots/*.webp` + `#btKnotZoomModal`):** las 10 tarjetas de `#btKnotsGrid` muestran láminas de 3 pasos en alta definición (`aspect-ratio: 21 / 11`), marcador animado `.bt-knot-step-focus` sin recargar la imagen y apertura en modal ampliador `#btKnotZoomModal`.
- **Agentes de Cambio (`#agentes`):** fotografía `.adc-hero-photo` proporcionada (`aspect-ratio: 16 / 10; max-height: 295px`), integración visual del emblema oficial y tarjetas `.adc-eje-item` coloreadas con los **4 Ejes Temáticos PJOS** (`#0284c7`, `#ea580c`, `#16a34a`, `#db2777`) en modo claro y `html[data-camp-mode="true"]`.

---

## 7. Identidad Diagonal, Fondo Atmosférico y HUD `v11.4.0`

- **Listón diagonal de marca (`.brand-logo`):** emula el listón inclinado oficial de *Agentes de Cambio* (`clip-path: polygon(0 0, 100% 0, calc(100% - 13px) 100%, 0 100%)`), gradiente institucional morado-azul, emblema Flor de Lis en medallón translúcido, texto blanco y badge **SCOUT** amarillo inclinado (`skewX(-8deg)`). Se compacta bajo `560px` sin desbordar en `390px` ni `375px`.
- **Fondo limpio blanco/negro + degradados sutiles (`.bt-ambient-bg`):** base pura (`#ffffff` claro / `#05070d` negro obsidiana oscuro) con tarjetas limpias casi opacas (`rgba(255,255,255,0.94)` / `rgba(11,14,22,0.93)`) sobre tres orbes radiales sutiles morado, azul e índigo (`.bt-ambient-orb`). En **Modo Estándar** flotan con desplazamiento GPU (`btAmbientDriftA/B/C`); en **Modo Lite** (`html[data-bt-perf="lite"]`) y `prefers-reduced-motion: reduce` permanecen **visibles y estáticos** sin animación.
- **HUD translúcido y micro-interacciones:** `.main-header` y `.bt-unified-dock` usan cristal translúcido en Estándar (sólido en Lite), barra `.scroll-progress` degradada morado→cian, subrayado animado en `.desktop-quick-nav .nav-link` y píldora activa superior en `.bt-dock-item.is-active`.

---

## 8. Pulido Integral de Botones, Animaciones y Reestructuración Visual `v11.5.0`

- **Cero botones sin estilo en todo el DOM:** Cobertura explícita en modos claro y oscuro (`html[data-camp-mode="true"]`) para `.forum-like-btn` (`.is-liked`), `.forum-flag-btn`, `.forum-tag-pill.active` / `.is-active`, `.forum-tag-chip`, `.bt-smart-ods-pill` (`.is-active`), `.bt-wiz-action` (`.is-primary`), `.btn-pdf-toggle-mode` / `.btn-pdf-share` / `.btn-pdf-switch-text` / `.bt-pdfjs-bmk-chip` / `#imgBgToggleBtn` / `#imgResetZoomBtn` y `.bt-cipher-glyph-card` (`.is-selected`).
- **Física táctil unificada y rieles refinados:** Escala `:active` uniforme (`0.97`) en botones, iconos y píldoras, `.bt-icon-btn` con elevación sutil, contraste corregido en botones ghost en modo oscuro y rieles `.bt-tabs` encapsulados con borde neutro-cristalino. Apagado estricto de animaciones, brillos `::after` y transiciones en `html[data-bt-perf="lite"]`.
- **Reorganización de jerarquía:** En **Inicio**, los controles de sección y azar se integran en la cabecera de `#buscador`. En **Biblioteca** y **Guía**, `.bt-subview-bar` se funde con el flujo de página y `.subcat-bar-shell` colapsado elimina cajas vacías. En **Editor de archivos**, `#smartFormWorkspace` abre de inmediato arriba del pliegue con botón `Catálogo (16) ↓` hacia `#btTemplatesGridDetails`. En `#aportar`, diseño compacto en barra horizontal única.

---

## 9. Rediseño Estructural "Scout Atelier" `v12.0.0`

- **Navegación encapsulada + Dock Isla Móvil:** `.desktop-quick-nav` vive en una cápsula flotante translúcida con pastilla activa de alto contraste (tinta `#0b1120` en claro / degradado índigo-violeta en oscuro), manteniendo intacto el listón diagonal `.brand-logo` y `.main-header::before` para evitar containing-block en `#navegacion-principal`. El drawer lateral se eleva como tarjeta flotante redondeada (`20px`) y `#unifiedBottomDock` pasa a ser una isla flotante redondeada (`22px`) en móvil (`<= 960px`).
- **Portada Editorial Abierta + Spotlight + Bento Grid 12-col:** `#inicio` libera el título monumental **BiblioTech Scout `by Liam`** y la fotografía editorial directo sobre el lienzo blanco/obsidiana con orbes azul-morado; `#buscador` adopta formato *Spotlight Command Bar* con barra de entrada cápsula (`56px`); y `#btWorkspaceHub` organiza los 8 apartados independientes en un Bento Grid asimétrico (`4+5+3`, `4+4+4`, `7+5`) con medallas squircle, botón flecha circular `→` y 4 puntos de color PJOS en *Ejes Temáticos*.
- **Sistema de Botones Monolith Pill y Vistas Renovadas:** geometría cápsula (`999px`) para todos los botones canónicos y circular (`999px`) para `.bt-icon-btn`, cajones `.bt-disclosure` con indicador circular, tarjetas de galería en Biblioteca con zoom sutil, lienzo punteado de estudio en `#smartFormWorkspace`, y franja `#aportar` redondeada sobre el pie minimalista con animaciones ASMAC y World Scouting.

## 10. Refinamiento Estructural y Cero Controles Rotos (`v12.1.0`)

- **Espacios de trabajo dedicados sin acordeones comprimidos:** `#editor-formatos` usa barra superior de 4 pestañas de ancho completo (`#btEditorModeTabs`: `Editor (16)`, `Asistente`, `Progresión`, `Perfil local`) con cambio automático al abrir una plantilla; `#skills` separa `Silbato` y `Práctica` en sus propias pestañas (7 en total) con `min-width: 0` en `.bt-skill-subbox`.
- **Modales y cajones 100 % opacos:** `.main-nav`, `.modal-container.bt-reader-v2`, `.bt-consent-card`, `.bt-settings-card` y `.saved-drawer` usan fondos sólidos (`#ffffff` claro / `#0a0f1d` oscuro) sin transparencias sobre contenido inferior.
- **Lector depurado y 12 estados interactivos completos:** se eliminan botones duplicados en la barra PDF (`Abrir en pestaña` / `Texto` / `Descargar` viven en un solo lugar), se corrige `.bt-reader-related-bar.is-collapsed .bt-reader-related-grid { display: none; }` y se completan estilos para cuadrícula de imágenes (`.is-checker`), lectura en voz alta (`.is-speaking`), checks activos (`.is-checked`), alertas de carga (`.is-warn`) e impresión aislada (`bt-print-answer-mode`, `bt-print-rally-mode`).
