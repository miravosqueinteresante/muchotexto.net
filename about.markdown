---
layout: page
title: Acerca de MuchoTexto
permalink: /about/
description: "Conocé al autor de muchotexto.net, su trayectoria en anotación de datos y análisis de IA, y la filosofía de lectura profunda del medio digital."
---

**muchotexto.net** es el observatorio de inteligencia artificial en Paraguay, un medio digital de **César Sánchez** dedicado al análisis del país, la tecnología y las ideas que importan. Asistido por inteligencia artificial para investigar, cruzar datos y generar contenido.

## Sobre el autor

César Sánchez empezó a explorar la tecnología antes de que existiera un nombre para lo que hace. En 2005 fundó **thelemongroup.net**, uno de los primeros medios digitales sobre tecnología en Paraguay, en una época en que publicar en internet requería saber de servidores, DNS y HTML escrito a mano. Desde entonces ha combinado el desarrollo web con la comunicación digital, todo esto con un pie en el código y otro en la estrategia.

Trabajó desarrollando sitios web y aplicaciones para empresas paraguayas, colaboró con marcas en la creación de los primeros contenidos patrocinados del país y dio charlas sobre nuevos medios en universidades, agencias de publicidad y eventos de tecnología. Esa combinación de perfiles —desarrollador que entiende de comunicación, comunicador que entiende de datos— es lo que define su enfoque actual.

Hoy trabaja como consultor en proyectos de automatización con inteligencia artificial generativa, anotación de datos para modelos de lenguaje y desarrollo de soluciones basadas en IA aplicada. Ha trabajado con marcas como Coca-Cola en la generación de contenido visual con IA.

## Qué vas a encontrar

### Pulso Paraguay

Un reporte diario automatizado que recolecta, procesa y sintetiza las noticias tech más relevantes del país. El sistema lee {{ site.data.fuentes | size }} fuentes paraguayas vía RSS —ABC Color (Tecnología, Ciencia y Nacionales), La Nación, NPY y La Tribuna— y aplica un filtro temático estricto: solo inteligencia artificial, infraestructura digital, energía para data centers, regulación tecnológica, startups y ciencia aplicada. El resultado es un informe estructurado en secciones:

- **Secciones temáticas**: inteligencia artificial, energía y data centers, infraestructura digital, regulación y gobernanza tech, innovación y startups, ciencia aplicada. Solo se incluyen las secciones con noticias del día.
- **Top 3 del día**: los tres temas tech de mayor relevancia.
- **Insight tech**: un párrafo de lectura transversal que conecta los temas de la jornada.
- **Fuentes consultadas**: lista completa de los medios utilizados.

El Pulso Paraguay se publica automáticamente todas las mañanas a las 09:00 (hora paraguaya) mediante GitHub Actions. La inteligencia artificial lee, resume y organiza, pero no inventa hechos ni nombres: todo dato proviene de las fuentes originales. Cada publicación es revisada diariamente por el editor humano.

### Editorial Diaria

Cada noche, el sistema toma el Pulso Paraguay más reciente y genera un artículo de opinión con profundidad cultural, filosófica, sociológica y política. La editorial no repite las noticias: las analiza. Busca patrones, contradicciones, silencios. Pregunta qué dicen los acontecimientos del día sobre el Paraguay que somos y el que queremos ser.

Las editoriales son generadas por Gemini 3.1 Flash Lite (con modelos de respaldo ante sobrecarga) con un system prompt que define una voz editorial consistente: español paraguayo natural, compromiso con la verdad, perspectiva crítica, sin sensacionalismo ni partidismo. Cada editorial se basa exclusivamente en la información verificada del Pulso Paraguay que analiza: si el Pulso del día no está disponible por un atraso en la publicación, toma el más reciente, siempre que no tenga más de 2 días de antigüedad, y se fecha con el contenido analizado. Al igual que el Pulso, cada editorial es revisada por el editor humano el día de su publicación.

### Artículos de fondo

Ensayos long-form de investigación y análisis de 1.500 a 2.500 palabras que cruzan tecnología, política, economía, filosofía y cultura desde una perspectiva paraguaya. Cada artículo pasa por un proceso de investigación con múltiples fuentes, verificación de datos cruzada y redacción cuidada, con todas las afirmaciones respaldadas por fuentes verificables.

El objetivo es aportar una perspectiva que hoy no abunda: el análisis profundo de la inteligencia artificial y la tecnología desde Paraguay, escrito en español y pensado tanto para lectores locales como para cualquiera que quiera entender qué está pasando en esta parte del mundo.

Algunos temas que hemos tratado: el proyecto Yguazú Digital con Taiwán, la tokenización del agro, la burbuja de la inteligencia artificial, la geopolítica de Peter Thiel en Paraguay, la primera encíclica papal sobre IA, y el uso de inteligencia artificial en el fútbol del Mundial 2026.

Todos estos análisis forman parte del [cluster de inteligencia artificial en Paraguay](/ia-en-paraguay/), la guía completa del sitio sobre el impacto de la IA en el país.

## Filosofía

**Observatorio de inteligencia artificial en Paraguay.** En un mundo de contenido efímero, apostamos por el texto que necesita tiempo para decir lo que tiene que decir. Sin pop-ups, sin muros de pago, sin scroll infinito. Solo texto, datos y análisis.

El sitio se sostiene con publicidad no intrusiva y seguirá siendo un espacio independiente.

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "Person",
  "@id": "https://muchotexto.net/#author",
  "name": "César Sánchez",
  "jobTitle": "Analista de IA y Tecnologia",
  "url": "https://muchotexto.net/about/",
  "sameAs": [
    "https://www.linkedin.com/in/cesar-sanchez-melgarejo/",
    "https://github.com/miravosqueinteresante",
    "https://x.com/cesanz"
  ],
  "knowsAbout": [
    "Inteligencia Artificial",
    "Anotación de Datos",
    "Tecnología en Paraguay",
    "SEO"
  ],
  "worksFor": {
    "@type": "Organization",
    "name": "MuchoTexto",
    "url": "https://muchotexto.net"
  }
}
</script>
