// Generador de páginas estáticas indexables para Google (/guias/<slug>/index.html)
// y sitemap.xml automático para BiblioTech Scout (0 frameworks, GitHub Pages ready).
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const ROOT = process.cwd();
const SITE_URL = "https://ey-liam.github.io/bibliotech-scouts";
const OG_IMAGE = `${SITE_URL}/img/og-bibliotech.png`;
const TODAY = "2026-12-28";

const SEO_PAGES = [
  {
    slug: "foros-provinciales-coordinadores",
    kicker: "Participación Juvenil ASMAC · 2026",
    title: "Foros Provinciales Scouts: Representantes Juveniles, Coordinadores, Asesores y Evaluaciones",
    metaTitle: "Foros Provinciales Scouts ASMAC: Coordinadores CPRC, CPRJ, Tropa y Asesores | BiblioTech Scout",
    description:
      "Guía oficial ASMAC para Foros Provinciales: por qué NO se les dice foristas, requisitos para Representantes Juveniles de Tropa y Coordinadores Entrantes y Salientes (CPRC/CPRJ), elección de Asesor y evaluaciones cada 4 meses.",
    ctaLabel: "Abrir guía interactiva de Foros y Red",
    ctaHref: "../../?vista=guia&tab=foros",
    secondaryLabel: "Consultar preguntas sobre Foros",
    secondaryHref: "../../?q=Foros+Provinciales+coordinadores+entrantes+salientes+asesor",
    highlights: [
      "NO se les dice «foristas»: son participantes, Representantes Juveniles (Tropa) o Coordinadores/as Entrantes y Salientes (CPRC en Comunidad y CPRJ en Clan).",
      "Edades límite de postulación: Tropa 10 a <14 años; CPRC máximo 15 años 11 meses; CPRJ entre 18 y 19 años 11 meses (gestión escalonada de 2 años).",
      "Elección del Asesor/a: convocatoria mínimo 15 días antes del Foro, Insignia de Madera vigente + Safe From Harm, elegido por el Comité en <=15 días con al menos 3 de 4 votos.",
      "Evaluaciones cada 4 meses desde el Foro Nacional (escala 5 / 3 / 1): Comité 38 criterios (mínimo 95/190 pts) y Asesor 28 criterios (mínimo 94/140 pts)."
    ],
    sections: [
      {
        heading: "1. Nomenclatura oficial (no se les dice «foristas»)",
        body: "De acuerdo con el Comunicado ASMAC/JSN/25.137 y las Guías de la Red de Caminantes (010) y La Red de Jóvenes (09), quienes asisten al Foro son participantes o portavoces de su Patrulla, Equipo o Clan. Quienes resultan electos se denominan Representantes Juveniles en Tropa de Scouts, y Coordinadores/as Entrantes (año 1) y Salientes (año 2) en el CPRC (Comunidad) y CPRJ (Clan), además de 2 suplentes por Comité."
      },
      {
        heading: "2. Cómo se organiza un Foro Provincial paso a paso",
        body: "Se realiza al menos 1 vez al año (mínimo 2 meses antes del Foro Nacional) en modalidad presencial, virtual o híbrida. La VPME/CPJP y la Subcomisión convocan junto con el CPRC o CPRJ; la VPA asegura espacios seguros 3 meses antes. Durante la sesión se elige mesa directiva (Presidenta/e, Secretaria/o, Lector/a), se trabajan ponencias y mesas sobre los 4 Ejes Temáticos, se aprueban enmiendas y Recomendaciones Finales (1 voto individual por participante), se eligen Representantes o Coordinadores Entrantes por Patrulla, Equipo o Clan, se firma el Acta de Instalación y se da seguimiento con la metodología De FOROS a CASA."
      },
      {
        heading: "3. Elección del Asesor/a y evaluaciones cuatrimestrales",
        body: "El Asesor/a es un Scouter o Dirigente con registro vigente, Insignia de Madera vigente y Safe From Harm que acompaña bajo el principio de apoyo sin interferencia. Cada 4 meses desde el Foro Nacional la Red Provincial evalúa al Comité (mínimo 95 de 190 puntos) y el Comité evalúa a su Asesor/a (mínimo 94 de 140 puntos con acuerdo de al menos 3 de 4 coordinadores). Si hay incumplimiento reiterado, aplican actas de mejora, relevo por suplente o destitución irrevocable del asesor con nueva elección en máximo 1 mes."
      }
    ],
    faqs: [
      {
        q: "¿Se les dice foristas a los representantes o coordinadores de un Foro Scout?",
        a: "No. En la ASMAC el término foristas es incorrecto. Se les llama participantes a quienes asisten, Representantes Juveniles en Tropa y Coordinadores/as Entrantes y Salientes en Comunidad (CPRC/CNRC) y Clan (CPRJ/CNRJ)."
      },
      {
        q: "¿Cuál es la edad máxima para postularse a Coordinador Entrante del CPRC o CPRJ?",
        a: "En Comunidad de Caminantes (CPRC) máximo 15 años con 11 meses al momento de la elección; en Clan de Rovers (CPRJ) entre 18 y 19 años con 11 meses, para poder concluir los 2 años de gestión dentro de la sección."
      },
      {
        q: "¿Cada cuánto se evalúa al Comité y al Asesor?",
        a: "Cada 4 meses contados a partir del Foro Nacional, con escala Adecuado (5), Suficiente (3) e Insuficiente (1)."
      }
    ]
  },
  {
    slug: "manual-uniforme-scout",
    kicker: "Normativa Oficial ASMAC · Junio 2026",
    title: "Manual del Uniforme Scout ASMAC (Edición Junio 2026)",
    metaTitle: "Manual del Uniforme Scout ASMAC 2026 PDF y Colocación de Insignias | BiblioTech Scout",
    description:
      "Consulta el Manual del Uniforme Scout actualizado a junio 2026 (107 páginas): colocación de insignias PJOS, Marco Mundo Mejor, Especialidades FES, Compromiso Ciudadano y camisola oficial.",
    ctaLabel: "Abrir buscador del Manual del Uniforme",
    ctaHref: "../../?q=Manual+del+Uniforme+junio+2026+colocacion+insignias",
    secondaryLabel: "Explorar documentos de Uniforme",
    secondaryHref: "../../?vista=biblioteca",
    highlights: [
      "Edición vigente aprobada en junio 2026 (107 páginas), sustituyendo la versión de marzo 2019.",
      "Incluye colocación actualizada de progresiones PJOS (Cazaderos, Rumbos, Senderos, Rutas), Jade y Obsidiana.",
      "Cubre insignias del Marco Mundo Mejor (P8), Especialidades FES, pañoleta, cordones de liderazgo y camisola outdoor/polo.",
      "Lectura inmediata por streaming de página en celular y descarga offline en la app."
    ],
    sections: [
      {
        heading: "Qué cambió en el Manual del Uniforme 2026",
        body: "La actualización de junio 2026 armoniza el uniforme con el Programa de Jóvenes Orientado a la Sustentabilidad (PJOS), precisando la ubicación exacta de progresiones, insignias terminales, Flor de Lis Mundial actualizada, cintas de identificación y distintivos del Centenario Scout en México."
      },
      {
        heading: "Cómo consultar un artículo exacto en segundos",
        body: "Dentro de BiblioTech Scout puedes abrir el PDF oficial del Manual del Uniforme o escribir directamente en el buscador cualquier prenda o insignia (por ejemplo: pañoleta, cordón de liderazgo, insignia mundial, especialidades o camisola) para ver la cita exacta."
      }
    ],
    faqs: [
      {
        q: "¿Cuál es la edición vigente del Manual del Uniforme Scout en México?",
        a: "La edición aprobada en junio de 2026 (107 páginas), que actualiza la versión previa de marzo de 2019 para integrar las insignias del PJOS."
      },
      {
        q: "¿Las insignias del ENPE anterior siguen siendo portables?",
        a: "Sí, las insignias obtenidas bajo el ENPE conservan su portabilidad conforme a los lineamientos de transición vigentes."
      }
    ]
  },
  {
    slug: "especialidades-scouts-fes",
    kicker: "Programa Educativo PJOS · RECME",
    title: "Especialidades Scouts FES (82 Fichas Oficiales y Plantilla P5.1)",
    metaTitle: "82 Especialidades Scouts FES ASMAC (Conozco, Aplico, Comparto y P5.1) | BiblioTech Scout",
    description:
      "Explora las 82 Especialidades Scouts (FES) del PJOS divididas en los 4 Ejes Temáticos, con retos Conozco, Aplico y Comparto para Manada, Tropa, Comunidad y Clan, más editor de ficha P5.1 en PDF.",
    ctaLabel: "Buscar Especialidades FES ahora",
    ctaHref: "../../?q=Especialidades+Scouts+FES+Conozco+Aplico+Comparto",
    secondaryLabel: "Llenar formato P5.1 en el Editor",
    secondaryHref: "../../?vista=formatos",
    highlights: [
      "Catálogo completo de las 82 Fichas de Especialidades Scouts (FES) oficiales de RECME / ASMAC.",
      "Organizadas en los 4 Ejes Temáticos: Salud y Bienestar, Habilidades para la Vida, Medio Ambiente y Sustentabilidad, y Paz y Participación Comunitaria.",
      "Los 4 momentos prácticos: Descubro (elección y acuerdo), Conozco (investigación), Aplico (evidencias) y Comparto y Reflexiono (servicio).",
      "Editor local 100% privado para llenar y descargar tu formato P5.1 en PDF desde el celular."
    ],
    sections: [
      {
        heading: "Cómo obtener una Especialidad Scout en el PJOS",
        body: "Elige una especialidad del catálogo de 82 FES (o propón una especialidad libre en tu formato P5.1), acuerda los retos de Conozco, Aplico y Comparto con tu Scouter y Consejo de Sección, reúne evidencias prácticas y comparte lo aprendido mediante un taller o servicio."
      }
    ],
    faqs: [
      {
        q: "¿Cuántas Especialidades Scouts oficiales existen en RECME?",
        a: "El catálogo oficial cuenta con 82 Fichas de Especialidades Scouts (FES) distribuidas en los 4 Ejes Temáticos del PJOS, además de la opción de proponer especialidades libres mediante la plantilla P5.1."
      }
    ]
  },
  {
    slug: "ejes-tematicos-pjos",
    kicker: "Programa de Jóvenes Orientado a la Sustentabilidad",
    title: "Los 4 Ejes Temáticos del PJOS y Agentes de Cambio",
    metaTitle: "Los 4 Ejes Temáticos del PJOS ASMAC: Colores, Etapas y Agentes de Cambio | BiblioTech Scout",
    description:
      "Conoce los 4 Ejes Temáticos del PJOS (Salud y Bienestar, Habilidades para la Vida, Medio Ambiente y Sustentabilidad, Paz y Participación Comunitaria), sus colores oficiales, etapas por sección y laboratorios interactivos.",
    ctaLabel: "Abrir espacio de Ejes Temáticos",
    ctaHref: "../../?vista=ejes",
    secondaryLabel: "Ver Agentes de Cambio",
    secondaryHref: "../../?vista=agentes",
    highlights: [
      "Salud y Bienestar (Azul / Cian): Cazadero Raksha, Rumbo Tortuga Lora, Sendero Cenit y Ruta Kikapú.",
      "Habilidades para la Vida (Naranja): Cazadero Bagheera, Rumbo Ocelote, Sendero Cima y Ruta Maya.",
      "Medio Ambiente y Sustentabilidad (Verde): Cazadero Hermano Gris, Rumbo Venado Cola Blanca, Sendero Cúspide y Ruta Otomí.",
      "Paz y Participación Comunitaria (Rosa / Magenta): Cazadero Baloo, Rumbo Quetzal, Sendero Cumbre y Ruta Wixárika."
    ],
    sections: [
      {
        heading: "Qué son los 4 Ejes Temáticos y cómo se vinculan con los ODS",
        body: "Los 4 Ejes Temáticos estructuran el aprendizaje integral del PJOS en todas las secciones (Manada, Tropa, Comunidad y Clan), conectando retos personales, Especialidades FES, proyectos de Agentes de Cambio.MX e insignias del Marco Mundo Mejor con los 17 Objetivos de Desarrollo Sostenible."
      }
    ],
    faqs: [
      {
        q: "¿Cuáles son los 4 Ejes Temáticos del PJOS en la ASMAC?",
        a: "Salud y Bienestar (azul/cian), Habilidades para la Vida (naranja), Medio Ambiente y Sustentabilidad (verde) y Paz y Participación Comunitaria (rosa/magenta)."
      }
    ]
  },
  {
    slug: "formatos-oficiales-asmac",
    kicker: "Editor Offline 100% Privado · PDF y Firma Digital",
    title: "Formatos Oficiales Scouts ASMAC: Ficha Médica, Permisos JL302–JL306 y Plantillas P1–P9",
    metaTitle: "Ficha Médica Scout, Permiso JL304 / JL306 y Formatos RECME P1–P9 Editables | BiblioTech Scout",
    description:
      "Llena y descarga en PDF sin internet los 16 formatos oficiales ASMAC: Ficha de Salud (2 hojas), Permiso JL304, serie JL302–JL306, FES P5.1, Cédula SMART P6.2, Mundo Mejor P8 e Insignias Finales P9.",
    ctaLabel: "Abrir Editor de Archivos PDF",
    ctaHref: "../../?vista=formatos",
    secondaryLabel: "Consultar serie JL302–JL306",
    secondaryHref: "../../?q=participacion+menores+JL306+JL304+JL302",
    highlights: [
      "16 plantillas oficiales listas para llenar directo desde celular o computadora con firma digital y exportación en PDF.",
      "100% privado y local: tus datos personales, CUM y firmas jamás salen de tu dispositivo.",
      "Cubre Ficha de Salud (2 páginas), Permiso de Ingreso JL304, P1, P2, FES P5.1, SMART P6.2, Programa P6.3, Acta P6.4, Mundo Mejor P8, Insignias Finales P9.1–P9.4 y Vales NO 3.",
      "Guía clara para elegir entre JL306 (eventos menores registrados), JL304 (ingreso), JL302 (menores invitados), JL305 (mayores registrados) y JL303 (adultos no asociados)."
    ],
    sections: [
      {
        heading: "Qué formato JL se usa para participación de menores y eventos",
        body: "Para salidas y eventos con menores registrados en SISAS corresponde el formato JL306 (Autorización de participación en eventos por padres/tutores); para ingreso inicial de menores a la ASMAC se usa JL304; para menores invitados sin registro corresponde JL302; y para mayores de edad se emplean JL305 (registrados) o JL303 (no asociados), siempre acompañados de Ficha Médica vigente y política A Salvo del Peligro."
      }
    ],
    faqs: [
      {
        q: "¿Qué formato se requiere para que un menor registrado participe en un evento o campamento Scout?",
        a: "El formato oficial JL306 (Autorización de participación en eventos por parte de padres o tutores), acompañado de su Ficha Médica vigente."
      }
    ]
  },
  {
    slug: "nudos-y-claves-scouts",
    kicker: "Skills de Campo · 100% Offline",
    title: "Claves Scouts (Murciélago, Morse, Semáforo) y Guía Visual de Nudos y Amarres",
    metaTitle: "Traductor de Claves Scouts (Murciélago, Morse, Semáforo) y Nudos HD | BiblioTech Scout",
    description:
      "Traductor interactivo de 20 claves scouts (Semáforo, Morse con audio, Murciélago, Baden Powell, Sufamelico, Gato, Pigpen), 10 nudos y amarres paso a paso en HD y toques oficiales de silbato ASMAC.",
    ctaLabel: "Abrir Traductor de Claves y Nudos",
    ctaHref: "../../?vista=skills",
    secondaryLabel: "Ver guía de Nudos y Amarres",
    secondaryHref: "../../?vista=skills#nudos",
    highlights: [
      "Traductor interactivo con 20 claves tradicionales: Semáforo visual con banderines, Morse con audio y destello, Murciélago, Agujerito, Baden Powell, Sufamelico, Parelinofu, Cenit-Polar, Gato, Pigpen y más.",
      "10 nudos y amarres esenciales en láminas HD de 3 pasos: Rizo, Vuelta de Escota, Pescador, Ballestrinque, As de Guía, Margarita, Tensor, Amarre Cuadrado, Diagonal y Trípode.",
      "Toques oficiales de silbato ASMAC con reproductor de audio y esquemas de formaciones.",
      "Funciona 100% sin señal en campamento y permite compartir tarjetas visuales por WhatsApp o Instagram."
    ],
    sections: [
      {
        heading: "Claves más usadas en juegos de pista y campamentos",
        body: "La clave Murciélago (M=0, U=1, R=2, C=3, I=4, E=5, L=6, A=7, G=8, O=9), el código Morse, el Semáforo con banderines y sustituciones por parejas como Baden Powell o Sufamelico pueden practicarse en tiempo real y descargarse como hoja imprimible para actividades de Patrulla o Comunidad."
      }
    ],
    faqs: [
      {
        q: "¿Cómo funciona la clave Murciélago Scout?",
        a: "Asigna un dígito del 0 al 9 a cada letra de MURCIELAGO (M=0, U=1, R=2, C=3, I=4, E=5, L=6, A=7, G=8, O=9) y conserva sin cambio las demás letras; por ejemplo, SCOUT se escribe S391T."
      }
    ]
  },
  {
    slug: "mochila-campamento-scout",
    kicker: "Preparación de Salidas y Campamentos",
    title: "Cómo Armar tu Mochila Scout de Campamento, Ataque y Equipo de Bolsillo",
    metaTitle: "Cómo Armar la Mochila Scout: Campamento, Ataque y Equipo de Bolsillo | BiblioTech Scout",
    description:
      "Checklist interactivo y diagrama por zonas de peso para armar tu mochila scout de campamento, mochila de ataque de 1 día y equipo de bolsillo según clima templado, lluvia o frío.",
    ctaLabel: "Abrir Checklist Interactivo de Mochila",
    ctaHref: "../../?vista=skills#mochila",
    secondaryLabel: "Ver Skills de Campismo y Brújula",
    secondaryHref: "../../?vista=skills",
    highlights: [
      "Distribución anatómica por 4 zonas: Cabezal (acceso rápido), Espalda media (carga pesada pegada al cuerpo), Fondo (sleeping y ropa seca) y Exterior.",
      "Cálculo automático de peso recomendado (15% a 20% de tu peso corporal) con barra indicadora.",
      "Listas ajustables por modalidad (Campamento, Ataque 1 día, De Bolsillo) y clima (Templado, Lluvia, Frío).",
      "Comparte tu resumen de mochila lista por WhatsApp o Instagram Stories."
    ],
    sections: [
      {
        heading: "Regla de oro del peso en la mochila scout",
        body: "Mantén los objetos más pesados pegados a tu espalda a la altura media-alta, guarda el sleeping y cambios de ropa en bolsa seca en el fondo y deja lámpara, botiquín personal, agua y chamarra impermeable al alcance rápido."
      }
    ],
    faqs: [
      {
        q: "¿Cuánto peso máximo debe cargar una mochila scout?",
        a: "Lo recomendable es entre el 15% y máximo 20% del peso corporal del joven para cuidar espalda y rodillas durante caminatas."
      }
    ]
  },
  {
    slug: "secciones-scouts-asmac",
    kicker: "Estructura Educativa ASMAC · SISAS",
    title: "Secciones Scouts en México: Edades SISAS, Lemas e Insignias Finales PJOS",
    metaTitle: "Secciones Scouts ASMAC: Edades Oficiales SISAS, Progresiones e Insignias | BiblioTech Scout",
    description:
      "Guía oficial de las 4 secciones juveniles ASMAC (Manada de Lobatos, Tropa de Scouts, Comunidad de Caminantes y Clan de Rovers): edades exactas en SISAS, progresiones PJOS e Insignias Finales.",
    ctaLabel: "Explorar Guía de Secciones",
    ctaHref: "../../?vista=guia",
    secondaryLabel: "Ir a Biblioteca Oficial",
    secondaryHref: "../../?vista=biblioteca",
    highlights: [
      "Manada de Lobatos (6 a <10 años · Siempre lo Mejor): 4 Cazaderos e Insignia Final Alfa Jade y Obsidiana.",
      "Tropa de Scouts (10 a <14 años · Siempre Listos): 4 Rumbos e Insignia Final Águila Real Jade y Obsidiana.",
      "Comunidad de Caminantes (14 a <18 años · Siempre Adelante): 4 Senderos e Insignia Final Everest Jade y Obsidiana.",
      "Clan de Rovers (18 a <22 años · Servir): 4 Rutas e Insignia Final Horquilla Baden Powell Jade y Obsidiana."
    ],
    sections: [
      {
        heading: "Edades reglamentarias vigentes en SISAS",
        body: "Conforme al Reglamento 2023 y el Comunicado ASMAC/JSN/25.051, las edades de ingreso y paso de sección aplican de manera estricta en SISAS: Manada (6 a <10), Tropa (10 a <14), Comunidad (14 a <18) y Clan (18 a <22 años)."
      }
    ],
    faqs: [
      {
        q: "¿Cuáles son las edades oficiales de las secciones scouts en México?",
        a: "Manada de Lobatos: 6 a menos de 10 años; Tropa de Scouts: 10 a menos de 14 años; Comunidad de Caminantes: 14 a menos de 18 años; Clan de Rovers: 18 a menos de 22 años."
      }
    ]
  }
];

function esc(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function renderPage(page) {
  const canonical = `${SITE_URL}/guias/${page.slug}/`;
  const faqSchema = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: page.faqs.map((f) => ({
      "@type": "Question",
      name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a }
    }))
  };
  const breadcrumbSchema = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "BiblioTech Scout", item: `${SITE_URL}/` },
      { "@type": "ListItem", position: 2, name: page.title, item: canonical }
    ]
  };
  const articleSchema = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: page.title,
    description: page.description,
    inLanguage: "es-MX",
    dateModified: TODAY,
    author: { "@type": "Person", name: "Liam Durán" },
    publisher: { "@type": "Organization", name: "BiblioTech Scout" },
    image: OG_IMAGE,
    mainEntityOfPage: canonical
  };

  const relatedLinks = SEO_PAGES.filter((p) => p.slug !== page.slug)
    .slice(0, 4)
    .map((p) => `<a class="rel-chip" href="../${p.slug}/">${esc(p.title.split(":")[0])}</a>`)
    .join("\n        ");

  return `<!DOCTYPE html>
<html lang="es-MX">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${esc(page.metaTitle)}</title>
  <meta name="description" content="${esc(page.description)}" />
  <meta name="author" content="Liam Durán - Provincia TLXH" />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="${canonical}" />
  <link rel="icon" type="image/png" href="../../img/favicon.png" />
  <meta property="og:type" content="article" />
  <meta property="og:site_name" content="BiblioTech Scout" />
  <meta property="og:locale" content="es_MX" />
  <meta property="og:title" content="${esc(page.metaTitle)}" />
  <meta property="og:description" content="${esc(page.description)}" />
  <meta property="og:url" content="${canonical}" />
  <meta property="og:image" content="${OG_IMAGE}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="${esc(page.metaTitle)}" />
  <meta name="twitter:description" content="${esc(page.description)}" />
  <meta name="twitter:image" content="${OG_IMAGE}" />
  <script type="application/ld+json">${JSON.stringify(articleSchema)}</script>
  <script type="application/ld+json">${JSON.stringify(faqSchema)}</script>
  <script type="application/ld+json">${JSON.stringify(breadcrumbSchema)}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root { --bg:#fbfaf7; --card:#ffffff; --ink:#101828; --muted:#475467; --line:#e7e3d9; --brand:#5b21b6; --blue:#0284c7; --soft:#f3f0ff; }
    @media (prefers-color-scheme: dark) {
      :root { --bg:#080b12; --card:#121723; --ink:#f8fafc; --muted:#cbd5e1; --line:rgba(148,163,184,0.2); --brand:#8b5cf6; --blue:#38bdf8; --soft:rgba(139,92,246,0.16); }
    }
    * { box-sizing: border-box; }
    body { margin:0; font-family:'Plus Jakarta Sans',system-ui,sans-serif; background:var(--bg); color:var(--ink); line-height:1.65; }
    .wrap { max-width: 880px; margin: 0 auto; padding: 24px 18px 64px; }
    .topbar { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; margin-bottom:24px; }
    .brand { display:inline-flex; align-items:center; gap:10px; text-decoration:none; color:#fff; font-family:'Outfit',sans-serif; font-weight:800; padding:8px 20px 8px 12px; background:linear-gradient(135deg,#5b21b6 0%,#4f46e5 55%,#0284c7 100%); clip-path:polygon(0 0,100% 0,calc(100% - 12px) 100%,0 100%); border-radius:10px 4px 10px 10px; }
    .brand img { width:26px; height:26px; border-radius:6px; }
    .hero { background:var(--card); border:1px solid var(--line); border-radius:22px; padding:28px; margin-bottom:22px; }
    .kicker { display:inline-block; font-size:0.78rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:var(--brand); background:var(--soft); padding:4px 12px; border-radius:999px; margin-bottom:12px; }
    h1 { font-family:'Outfit',sans-serif; font-size:clamp(1.6rem,3.6vw,2.35rem); line-height:1.18; margin:0 0 12px; letter-spacing:-0.02em; }
    .lead { color:var(--muted); margin:0 0 20px; font-size:1.03rem; }
    .cta-row { display:flex; flex-wrap:wrap; gap:10px; }
    .btn { display:inline-flex; align-items:center; justify-content:center; padding:12px 20px; border-radius:12px; font-weight:700; text-decoration:none; font-size:0.95rem; }
    .btn-primary { color:#fff; background:linear-gradient(135deg,#6d28d9 0%,#4f46e5 55%,#0284c7 100%); }
    .btn-secondary { color:var(--brand); background:var(--soft); border:1px solid var(--line); }
    .card { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:22px 24px; margin-bottom:16px; }
    h2 { font-family:'Outfit',sans-serif; font-size:1.25rem; margin:0 0 10px; }
    ul { margin:0; padding-left:20px; }
    li { margin-bottom:8px; }
    .faq-item { border-top:1px solid var(--line); padding:14px 0; }
    .faq-item:first-of-type { border-top:0; padding-top:4px; }
    .faq-q { font-weight:700; margin:0 0 4px; }
    .faq-a { color:var(--muted); margin:0; }
    .rel-row { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }
    .rel-chip { text-decoration:none; color:var(--ink); background:var(--card); border:1px solid var(--line); padding:8px 14px; border-radius:999px; font-size:0.88rem; font-weight:600; }
    footer { margin-top:34px; color:var(--muted); font-size:0.88rem; text-align:center; }
    footer a { color:var(--brand); font-weight:600; }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="topbar">
      <a class="brand" href="../../">
        <img src="../../img/logo-flor.png" alt="BiblioTech Scout" width="26" height="26" />
        <span>BiblioTech Scout</span>
      </a>
      <a class="btn btn-secondary" href="../../">Ir a la plataforma completa</a>
    </header>

    <main>
      <article class="hero">
        <span class="kicker">${esc(page.kicker)}</span>
        <h1>${esc(page.title)}</h1>
        <p class="lead">${esc(page.description)}</p>
        <div class="cta-row">
          <a class="btn btn-primary" href="${page.ctaHref}">${esc(page.ctaLabel)}</a>
          <a class="btn btn-secondary" href="${page.secondaryHref}">${esc(page.secondaryLabel)}</a>
        </div>
      </article>

      <section class="card" aria-label="Puntos clave">
        <h2>Puntos clave verificados</h2>
        <ul>
          ${page.highlights.map((h) => `<li>${esc(h)}</li>`).join("\n          ")}
        </ul>
      </section>

      ${page.sections
        .map(
          (s) => `<section class="card">
        <h2>${esc(s.heading)}</h2>
        <p>${esc(s.body)}</p>
      </section>`
        )
        .join("\n\n      ")}

      <section class="card" aria-label="Preguntas frecuentes">
        <h2>Preguntas frecuentes</h2>
        ${page.faqs
          .map(
            (f) => `<div class="faq-item">
          <p class="faq-q">${esc(f.q)}</p>
          <p class="faq-a">${esc(f.a)}</p>
        </div>`
          )
          .join("\n        ")}
      </section>

      <section aria-label="Otras guías oficiales en BiblioTech Scout">
        <h2>Más guías oficiales en BiblioTech Scout</h2>
        <div class="rel-row">
        ${relatedLinks}
        </div>
      </section>
    </main>

    <footer>
      BiblioTech Scout · Biblioteca y Buscador Oficial ASMAC y WOSM · Creado por Liam Durán (Provincia TLXH) · <a href="../../">Abrir plataforma interactiva</a>
    </footer>
  </div>
</body>
</html>
`;
}

async function main() {
  for (const page of SEO_PAGES) {
    const dir = path.join(ROOT, "guias", page.slug);
    await mkdir(dir, { recursive: true });
    await writeFile(path.join(dir, "index.html"), renderPage(page), "utf8");
  }

  const urls = [
    { loc: `${SITE_URL}/`, priority: "1.0", changefreq: "weekly" },
    ...SEO_PAGES.map((p) => ({
      loc: `${SITE_URL}/guias/${p.slug}/`,
      priority: "0.85",
      changefreq: "monthly"
    }))
  ];

  const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${urls
  .map(
    (u) => `  <url>
    <loc>${u.loc}</loc>
    <lastmod>${TODAY}</lastmod>
    <changefreq>${u.changefreq}</changefreq>
    <priority>${u.priority}</priority>
  </url>`
  )
  .join("\n")}
</urlset>
`;
  await writeFile(path.join(ROOT, "sitemap.xml"), sitemap, "utf8");
  console.log(`SEO_OK: generadas ${SEO_PAGES.length} páginas en /guias/ y sitemap.xml (${urls.length} URLs)`);
}

main();
