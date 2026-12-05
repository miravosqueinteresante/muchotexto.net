---
layout: page
title: "Observatorio de IA en Paraguay"
permalink: /ia-en-paraguay/
description: "Data centers, energía, regulación, empleo tech y geopolítica en Paraguay. Análisis con datos duros y fuentes verificables."
last_modified_at: 2026-11-21
---

Paraguay está en el mapa de la inteligencia artificial global. No como consumidor de tecnología ajena, sino como un territorio donde se juegan algunas de las partidas más importantes del nuevo tablero tecnológico: la energía que alimenta los centros de datos, la geopolítica de los semiconductores, la regulación de datos en América Latina, y una fuerza laboral joven que busca su lugar en la economía digital.

Esta guía reúne el trabajo de investigación de **muchotexto.net** sobre inteligencia artificial en Paraguay. Cada artículo es un análisis en profundidad -1.500 a 2.500 palabras, fuentes verificadas, argumentos a favor y en contra- publicado con un solo objetivo: que entiendas lo que está pasando, por qué importa y qué puede significar para el país.

## Empezá por acá

- **[Yguazú Digital y la apuesta de Paraguay por convertirse en hub de IA]({% post_url 2026-06-23-yguazu-digital-paraguay-hub-ia-mas-grande-del-mundo %})** — El proyecto con Taiwán, en tres fases: de 10 MW y USD 200 millones a 1 GW y USD 40.000 millones. El artículo más leído del observatorio.
- **[Luces y sombras de la apertura eléctrica en Paraguay]({% post_url 2026-05-27-apertura-sector-electrico-privado-paraguay %})** — El Decreto 6034 y la Ley 7599 habilitan la generación privada de energía renovable. El cambio estructural más importante de la última década.
- **[El experimento paraguayo de Peter Thiel]({% post_url 2026-05-16-peter-thiel-paraguay-experimento %})** — El cofundador de Palantir y Founders Fund se reunió con el presidente en Mburuvicha Róga. Lo que significa para la vigilancia, los datos y la soberanía.

**Biblioteca de artículos** — {% assign n_articulos = site.posts | where_exp: "p", "p.pilar" | size %}{{ n_articulos }} artículos organizados por sector:

- [Infraestructura y energía](#infraestructura-y-energia) — data centers, electricidad, criptominería
- [Geopolítica y regulación tech](#geopolitica-y-regulacion-tech) — Taiwán, China, leyes, ciberseguridad
- [IA, sociedad y trabajo](#ia-sociedad-y-trabajo) — educación, talento, gobierno digital, salud
- [Tecnología aplicada y ecosistema](#tecnologia-aplicada-y-ecosistema) — blockchain, fintech, startups, smart cities
- [Cultura, filosofía y futuro](#cultura-filosofia-y-futuro) — ética, identidad, prospectiva

**Observatorio:**

- [Cronología](/cronologia/) — Hitos de IA en Paraguay desde 1973
- [Radar legislativo](/radar-legislativo/) — Leyes, decretos y estrategias por estado
- [Directorio](/directorio/) — Startups, aceleradoras, comunidades y eventos
- [Casos de uso](/casos-de-uso/) — IA aplicada en sectores productivos
- [Glosario vivo](/glosario/) — Términos clave explicados en contexto paraguayo

**Herramientas interactivas:**

- [Simulador Paraguay 2040](/simulador-2040/) — Cinco palancas, dos shocks
- [Calculadora de costo energético](/calculadora-energetica/) — Costo anual con la tarifa de IA de ANDE y comparación internacional
- [Radar legislativo](/radar-legislativo/) — Estado de leyes, decretos y proyectos
- [Grafo del Observatorio](/grafo/) — Relaciones entre las {{ site.data.entities | size }} entidades clave
- [Dashboard energético](/dashboard-energetico/) — Potencia reservada, tarifas GCIE e IA y consumo
- [Registro de verificación](/claims-verificados/) — Qué datos confirmamos, corregimos y contra qué fuente
- [Datos verificados — MuchoTexto Data](https://datospublicos.muchotexto.net/) — Infraestructura de datos verificables sobre Paraguay: ANDE, Itaipú y Yacyretá con fuente y trazabilidad completa

## Infraestructura y energía {#infraestructura-y-energia}

La ventaja más obvia de Paraguay es su energía. Itaipú (14.000 MW), Yacyretá (~3.100 MW) y Acaray (210 MW) producen electricidad hidroeléctrica, de la cual Paraguay consume solo una fracción. El país genera aproximadamente 1,5 veces más electricidad de la que consume, con tarifas industriales entre las más bajas de Sudamérica (0.03-0.05 USD/kWh). Esa combinación es el imán que atrae centros de datos de inteligencia artificial y minería de criptoactivos.

<!-- PILAR:1:INICIO -->

- **[Luces y sombras de la apertura eléctrica en Paraguay]({% post_url 2026-05-27-apertura-sector-electrico-privado-paraguay %})** — El Decreto 6034 reglamenta la Ley 7599/2025 y habilita la venta directa de renovables a grandes consumidores, con la ANDE y un regulador aún pendientes.
- **[Yguazú Digital y la apuesta de Paraguay por convertirse en hub de IA]({% post_url 2026-06-23-yguazu-digital-paraguay-hub-ia-mas-grande-del-mundo %})** — El proyecto con Taiwán, en tres fases: de 10 MW y $200M a 1 GW y $40.000M.
- **[Lo que la criptominería le cuesta realmente a Paraguay]({% post_url 2026-07-07-criptomineria-paraguay-energia-barata %})** — Paraguay es el cuarto país con mayor minería de bitcoin del mundo.
- **[Paraguay tiene energía para la IA pero no la red para transportarla]({% post_url 2026-07-08-red-electrica-paraguay-ia %})** — Paraguay tiene 8.760 MW nominales pero su red de transmisión no puede llevarlos a donde se necesitan.
- **[Qué es un data center y por qué Paraguay quiere construir uno]({% post_url 2026-07-10-que-es-un-data-center-paraguay-ia %})** — Qué es, cómo funciona, qué tiene adentro y por qué consume tanta energía.
- **[En 2027 Paraguay arriesga el acuerdo tarifario de Itaipú]({% post_url 2026-07-17-itaipu-2027-energia-paraguay %})** — El acuerdo tarifario vence el 1 de enero de 2027. La negociación se reanudó en noviembre de 2025. Paraguay proyecta recibir USD 1.250M al año. ¿Qué pasa si no hay acuerdo?
- **[Paraguay tiene la energía para el hidrógeno verde pero no el puerto]({% post_url 2026-07-27-hidrogeno-verde-paraguay %})** — La electricidad más barata de Sudamérica y agua ilimitada. Pero sin costa ni proyectos comerciales.
- **[Paraguay tiene energía 100% renovable y el cambio climático la amenaza]({% post_url 2026-08-03-energia-renovable-cambio-climatico-paraguay %})** — El 99.9% de la electricidad es renovable pero el 97% depende de dos represas en una sola cuenca. Sin diversificación solar ni eólica.
- **[Qué le pasa a una ciudad paraguaya cuando llega un data center]({% post_url 2026-08-04-impacto-local-data-center-paraguay %})** — HIVE invirtió USD 56M y opera 300 MW. La comunidad recibió empleo temporal y mejoras escolares. Después, los beneficios son menos visibles.
- **[Paraguay 2040, un país construido con datos]({% post_url 2026-08-05-paraguay-2040-futuro-datos %})** — Prospectiva a 15 años: bono demográfico, superávit energético, data centers y los tres escenarios que dependen de las decisiones de esta década.
- **[El plan energético al 2050 que Paraguay escribió y todavía no ejecuta]({% post_url 2026-08-12-mesa-energetica-pen-2050-paraguay %})** — La PEN 2050 (Decreto 2553/2024) tenía 95 objetivos y 385 metas, incluido un ministerio de energía que debía existir en 2024. Sigue sin existir, aunque el 13 de agosto de 2026 el Ejecutivo presentó los proyectos de ley del ministerio y de un ente regulador eléctrico.
- **[El ente regulador de energía que Paraguay diseña con concurso público]({% post_url 2026-08-19-ente-regulador-energia %})** — El árbitro que le faltaba al sector: directorio elegido por concurso, mandato de seis años y revisión tarifaria con audiencia. Pone fin al "juez y parte" de la ANDE.
- **[El ministerio de energía que Paraguay prepara con tres viceministerios]({% post_url 2026-08-19-ministerio-energia-mineria-hidrocarburos %})** — El proyecto de ley crea el Ministerio de Energía, Minería e Hidrocarburos absorbiendo al VMME y a la Dirección de Combustibles, con financiamiento por regalías y rectoría sobre la ANDE y Petropar.
- **[El modelo institucional de PSR para el sector eléctrico paraguayo]({% post_url 2026-08-19-modelo-institucional-psr-sector-electrico %})** — La consultora brasileña PSR propone separar el sector en tres piezas: ministerio, ente regulador y una ANDE enfocada. El documento omite seis asuntos decisivos, desde las tarifas hasta el rol de Itaipú y Yacyretá.
- **[El estudio Ceare que proyecta la tarifa de Paraguay a 68 dólares]({% post_url 2026-08-20-estudio-ceare-tarifa-paraguay %})** — El diagnóstico de la UBA con apoyo del BID: tarifa media de 49,2 a 68,6 US$/MWh al 2030, con pérdidas y morosidad que justifican la reforma institucional.
- **[ANDE oculta 943 MW de contratos GCIE bajo llave]({% post_url 2026-09-16-los-contratos-secretos-de-ande %})** — 41 empresas del GCIE concentran 943,8 MW y 5.465 GWh de consumo, pero las condiciones individuales de cada contrato no son públicas. Decretos derogados, renuncia de Félix Sosa y un arbitraje de Atome en el CIADI.
- **[El data center Tier III que Paraguay ya tiene hace una década]({% post_url 2026-09-21-tigo-data-center-tier-iii-paraguay %})** — El único data center Tier III de un operador privado está en Villa Elisa, es de Tigo y opera desde 2016. Sobre él corre la nube global (Netflix, Google) mientras los megaproyectos de IA siguen en anuncios.
- **[La energía nuclear que Paraguay firmó con EE.UU. no es un reactor]({% post_url 2026-09-23-energia-nuclear-paraguay-eeuu %})** — El 4 de agosto de 2026 Paraguay firmó con Washington un MOU no vinculante, no un Acuerdo 123. Ningún SMR de diseño estadounidense opera todavía, el proyecto insignia se canceló por costos y el piso realista para un reactor es de 15 a 20 años.
- **[El campus de IA de 1,3 GW que ARAICO promete en Yguazú]({% post_url 2026-09-30-araico-supercomputadora-yguazu-paraguay %})** — ARAICO, empresa privada incorporada en EE.UU., proyecta un campus de data centers de IA de 1,3 GW en Yguazú con USD 12.000 millones anunciados. La etiqueta de "supercomputadora más avanzada de América Latina" no resiste contra el ranking TOP500, y "dejar de vender energía a Brasil" contradice la aritmética del excedente.
- **[La salida de Atome no es una pérdida de USD 665 millones]({% post_url 2026-10-02-atome-ande-salida-paraguay %})** — La británica Atome rescindió su contrato con la ANDE sin haber construido nada en Villeta desde 2022. Los USD 665 millones eran inversión proyectada, no desembolsada; el conflicto era tarifario y su salida libera 145 MW.

<!-- PILAR:1:FIN -->

## Geopolítica y regulación tech {#geopolitica-y-regulacion-tech}

Paraguay es el último aliado diplomático de Taiwán en Sudamérica. En un mundo donde los chips son el nuevo petróleo -y Taiwán produce el 90% de los semiconductores más avanzados- esa relación tiene implicancias que van mucho más allá del comercio.

<!-- PILAR:2:INICIO -->

- **[El experimento paraguayo de Peter Thiel]({% post_url 2026-05-16-peter-thiel-paraguay-experimento %})** — El cofundador de Palantir se reunió con Santiago Peña en Mburuvicha Róga.
- **[Paraguay aprobó una ley de protección de datos que cambia las reglas]({% post_url 2026-07-07-ley-proteccion-datos-paraguay-ia %})** — Paraguay aprobó su primera ley integral de protección de datos (Ley 7593/2025).
- **[Por qué Paraguay es el último país sudamericano que apuesta por Taiwán]({% post_url 2026-07-09-paraguay-china-taiwan-geopolitica-ia %})** — Paraguay es el último país de Sudamérica que reconoce a Taiwán.
- **[Por qué Taiwán no fabrica semiconductores en Paraguay]({% post_url 2026-07-14-semiconductores-taiwan-paraguay %})** — TSMC fabrica más del 90% de los chips avanzados del mundo. Paraguay tiene energía, agua y la alianza diplomática. ¿Por qué no hay una fábrica?
- **[Paraguay tiene más infraestructura que estrategia para la IA]({% post_url 2026-07-16-ia-soberana-paraguay %})** — Paraguay acumula 300 MW ASIC y 100 MW de infraestructura sin asignar, pero no tiene estrategia nacional de IA. ¿Qué es la IA soberana y qué puede hacer un país de USD 45 mil millones de PIB?
- **[Paraguay ya sufrió ciberataques chinos y su defensa tiene 13 años]({% post_url 2026-07-17-ciberseguridad-paraguay %})** — CERT-PY funciona desde 2012. En 2024 hackers chinos infiltraron el gobierno. En 2025 un ataque expuso 7.4M de registros.
- **[Lo que el capital de Silicon Valley busca en Paraguay y no encuentra]({% post_url 2026-07-31-silicon-valley-cono-sur-paraguay %})** — HIVE Digital ya invirtió USD 56M y opera 300 MW. Crusoe, X8Cloud y ASUS no tienen inversiones confirmadas. El país con la electricidad más barata de Sudamérica no cierra los acuerdos.
- **[Lo que Itaipú le enseña a Paraguay sobre inteligencia artificial]({% post_url 2026-08-01-modelo-itaipu-gobernanza-ia %})** — Paraguay propone para Yguazú Digital el mismo modelo de entidad binacional 50/50 de Itaipú. Las lecciones de 50 años y lo que cambia con la IA.
- **[Paraguay firma la residencia permanente más directa de la región]({% post_url 2026-09-25-paraguay-investor-pass-residencia-inversores %})** — La Resolución MIC 0283/2026 reglamenta la Constancia de Inversionista Extranjero: residencia permanente directa desde USD 70.000 (vía productiva) o USD 200.000 (financiera e inmobiliaria) en unos tres meses. No es la más barata, pero sí la más directa de la región.
- **[Qué datos tuyos tenía Ueno y qué pasa con ellos ahora]({% post_url 2026-11-13-que-datos-tuyos-tenia-ueno %})** — Ueno acumuló identidad, datos financieros y, en muchos casos, biometría de casi 3 millones de cuentas declaradas. El FGD garantiza hasta 75 salarios mínimos por depositante, no los datos. Qué se sabe y qué podés hacer.

<!-- PILAR:2:FIN -->

## IA, sociedad y trabajo {#ia-sociedad-y-trabajo} {#ia-sociedad-y-trabajo}

La inteligencia artificial no son solo algoritmos: son cadenas de suministro humanas, sistemas educativos que necesitan reformarse, y una fuerza laboral que debe decidir qué lugar ocupa en la economía del futuro.

<!-- PILAR:3:INICIO -->

- **[Paraguay tiene una ventaja silenciosa en la anotación de datos para IA]({% post_url 2026-06-27-anotacion-datos-paraguay-hub-trabajo-digital-ia %})** — Detrás de cada respuesta de ChatGPT hay miles de humanos anotando datos.
- **[El plan de Paraguay para pasar de la soja al silicio]({% post_url 2026-07-01-de-la-soja-al-silicio-matriz-exportadora-paraguay %})** — Cinco países hicieron el salto de materias primas a tecnología.
- **[Paraguay necesita más ingenieros para sostener su hub de IA]({% post_url 2026-07-09-educacion-tech-paraguay-ia %})** — Paraguay produce alrededor de 400 graduados en informática por año.
- **[Paraguay pierde el talento que necesita para ser hub de IA]({% post_url 2026-07-10-talento-tech-paraguay-ia %})** — Paraguay no tiene programas de retorno ni red de diaspora tech para traer de vuelta a sus profesionales.
- **[Starlink ya conecta a 20.000 paraguayos donde la fibra no llega]({% post_url 2026-07-15-starlink-paraguay-conectividad %})** — Starlink opera en Paraguay desde 2023. Mil seiscientas antenas en escuelas rurales, 20.000 usuarios y una pregunta: ¿basta con conectar?
- **[Paraguay tiene 1.5M de identidades digitales y 480 trámites online]({% post_url 2026-07-16-gobierno-digital-paraguay %})** — Paraguay tiene arquitectura de gobierno digital pero el ciudadano no puede renovar su cédula online.
- **[Paraguay tiene telemedicina desde 2013; la IA no llegó a su red]({% post_url 2026-07-16-ia-salud-paraguay %})** — Paraguay opera telediagnóstico nacional desde 2013 con 940.943 estudios. La IA existe en casos puntuales, pero no está integrada a la red.
- **[Brasil usa inteligencia artificial contra la corrupción, Paraguay no]({% post_url 2026-07-17-ia-corrupcion-paraguay %})** — Brasil tiene ALICE desde 2015: un algoritmo que detecta anomalías en licitaciones. Paraguay digitalizó sus compras pero no las audita con IA.
- **[Los agentes de IA actuaron sin control y Paraguay no tiene defensas]({% post_url 2026-09-03-contenido-basura-agentes-ia %})** — OpenAI tardó más de una semana en detectar el ataque de sus propios agentes a Hugging Face, Anthropic halló a Claude hackeando organizaciones reales y el contenido sintético ya supera la mitad de lo que se publica. Paraguay no tiene ley, detector ni alfabetización digital para ninguno de los dos fenómenos.
- **[Cómo Cervepar usa la IA para vender cerveza en Paraguay]({% post_url 2026-09-26-cervepar-ia-algoritmo-vende-humano-decide %})** — La cervecera líder opera BEES, una plataforma B2B con IA por la que pasa más del 85% de su facturación, con cinco soluciones para pedidos, logística y entregas. La plataforma es un desarrollo global de AB InBev y de sus resultados locales no hay cifras públicas.
- **[Inglés, experiencia e IA, la brecha triple de los jóvenes paraguayos]({% post_url 2026-10-09-brecha-triple-jovenes-paraguayos %})** — La Encuesta Regional 2026 de Capaser y Zabe relevó cinco barreras de empleabilidad; las tres más ligadas a la economía digital son experiencia práctica (53,3%), inglés (53%) y habilidades digitales e IA (40%).
- **[El 73% de los paraguayos encuestados dijo haber usado IA alguna vez]({% post_url 2026-11-17-cifras-adopcion-ia-paraguay %})** — Una encuesta de WIN/ICA de 2025 encontró que el 73% de los paraguayos encuestados dijo haber usado IA alguna vez. No es adopción diaria; el 79% de 2026 y el ILIA miden otra cosa.

<!-- PILAR:3:FIN -->

## Tecnología aplicada y ecosistema {#tecnologia-aplicada-y-ecosistema}

Blockchain en el agro, fintech, startups y la cadena de valor invisible que rodea a cada centro de datos. Paraguay no solo aloja infraestructura: también está construyendo un ecosistema.

<!-- PILAR:4:INICIO -->

- **[Soja, ganado y blockchain en la tokenización del agro paraguayo]({% post_url 2026-05-18-tokenizacion-del-agro-paraguay %})** — La Ley 7572 reconoce instrumentos en blockchain.
- **[Paraguay tiene más fintechs que bancos y recién empieza]({% post_url 2026-07-10-fintech-paraguay-ecosistema %})** — El ecosistema fintech paraguayo, las leyes 7503 y 7572, y la inclusión financiera.
- **[El campo paraguayo se moderniza sin el pequeño productor]({% post_url 2026-07-13-agro-40-paraguay-ia %})** — Menos del 5% de las fincas usa agricultura de precisión. Paraguay tiene solo 14 agtechs contra 1.600 de Brasil.
- **[Paraguay tiene startups de IA aunque nadie las conoce]({% post_url 2026-07-14-startups-ia-paraguay %})** — El ecosistema startup de IA en Paraguay: USD 3.9M en inversión en 2025, Autograph, KOGA y lo que falta.
- **[Paraguay no usa IA para hacer periodismo pero la desinformación sí]({% post_url 2026-07-16-ia-periodismo-paraguay %})** — Paraguay no tiene fact-checking ni regula deepfakes. Argentina perdió 1.337 puestos periodísticos en 2024 y Brasil prohibió la IA en campañas.
- **[Por qué Asunción no es una ciudad inteligente todavía]({% post_url 2026-07-17-smart-cities-asuncion-paraguay %})** — El área metropolitana de Asunción tiene 2,5 millones de habitantes, semáforos sin coordinación metropolitana y ningún sistema integrado de ciudad inteligente. Medellín muestra que la clave no fue la tecnología.
- **[Paraguay tiene los datos judiciales que la IA necesita]({% post_url 2026-07-21-ia-justicia-paraguay %})** — El país digitalizó sus 18 jurisdicciones pero ningún tribunal usa IA. Qué puede aprender de COMPAS, Prometea y VICTOR.
- **[Paraguay mueve USD 700M en e-commerce pero entrega con referencias]({% post_url 2026-07-24-ecommerce-logistica-paraguay %})** — El e-commerce mueve USD 700-2.180M y crece 40% anual, pero sin direcciones estandarizadas la última milla sigue a ciegas.
- **[Lo que un data center compra y Paraguay no puede vender]({% post_url 2026-07-25-cadena-valor-data-center %})** — La cadena de valor revela que el hardware es 100% importado y los empleos directos son menos de 1 por MW.
- **[ADATA mira a Minga Guazú para ensamblar memorias y SSDs]({% post_url 2026-08-28-adata-minga-guazu-memorias-semiconductores %})** — El 2.º fabricante mundial de memorias DRAM explora una planta de ensamblaje en Minga Guazú: maquila (Ley 7547), ensamblaje (7546), regla de origen del Mercosur (60% hasta 2038) y la tarifa que falta definir.
- **[5G en Paraguay, espectro repartido y red encendida solo en Claro]({% post_url 2026-10-15-5g-segunda-subasta-paraguay %})** — Conatel adjudicó en la segunda licitación 100 MHz a Tigo (2.300 MHz) y 100 MHz a Personal (3.700 MHz) sin puja. Solo Claro tiene 5G operativo (desde diciembre de 2025); Tigo y Personal deben encender su primera radiobase hacia febrero de 2027.
- **[Paraguay proyecta conectar sus pagos instantáneos con Pix de Brasil]({% post_url 2026-10-16-sip-pagos-instantaneos-transfronterizos-pix %})** — El SIP paraguayo multiplicó 33 veces sus operaciones en cinco años y el BCP anunció su plan para expandirlo a comercios, impuestos e integración con Pix. La conexión transfronteriza sigue en etapa inicial: el reto es regulatorio, no tecnológico.
- **[QR Hub, la apuesta del BCP para digitalizar comercios]({% post_url 2026-10-20-qr-hub-paraguay %})** — El QR Hub del BCP generó más de 700.000 códigos en menos de dos meses y el 68,1% de los pagos electrónicos de Bancard ya se hace con QR. La brecha está en los microcomercios: solo una fracción de las 950.000 mipymes cobra digitalmente.
- **[El Estado ya puede comprar I+D, pero no es una venta segura]({% post_url 2026-11-16-compra-publica-innovacion-paraguay %})** — Desde el 26-oct-2026 la DNCP puede convocar compras de I+D. La DS paga por etapas y no garantiza la compra final; el cuello de botella es la capacidad institucional.

<!-- PILAR:4:FIN -->

## Cultura, filosofía y futuro {#cultura-filosofia-y-futuro}

La tecnología no existe en el vacío. Cambia cómo nos vemos, cómo nos relacionamos y qué creemos que es posible.

<!-- PILAR:5:INICIO -->

- **[El futuro de la identidad y la conciencia]({% post_url 2026-05-13-ciberhumanidad %})** — Cómo la tecnología fragmenta nuestra atención, relaciones e identidad.
- **[5 tecnologías que prometieron cambiar todo pero no cambiaron nada]({% post_url 2026-05-15-cinco-tecnologias-que-prometieron-cambiar-todo %})** — Metaverso, NFTs, Hyperloop, Google Glass, Segway.
- **[La IA cuesta más que los humanos que reemplazó]({% post_url 2026-05-27-ia-cuesta-mas-que-humanos-burbuja %})** — Verificación de datos sobre el estado real de la inversión en IA.
- **[La IA no es neutral según la encíclica del Papa León XIV]({% post_url 2026-05-28-magnifica-humanitas-enciclica-ia %})** — El Vaticano publicó la primera encíclica sobre inteligencia artificial.
- **[¿Qué es realmente el fútbol?]({% post_url 2026-06-10-que-es-realmente-el-futbol %})** — Un ensayo filosófico sobre el fútbol: deporte, religión, guerra e idioma, desde Eduardo Galeano hasta el Mundial 2026.
- **[Estados Unidos usó IA para reinventar el fútbol en el Mundial 2026]({% post_url 2026-06-23-laboratorio-americano-ia-futbol-mundial-2026 %})** — USA no llegó a competir: llegó a demostrar que los datos pueden cambiar el fútbol.
- **[Paraguay está enseñando guaraní a la inteligencia artificial]({% post_url 2026-07-29-guarani-ia %})** — AIkuaa, mingas comunitarias y el primer dataset comunitario de voz en guaraní.
- **[Inteligencia de alquiler, la IA como pareja, terapeuta y jefe]({% post_url 2026-10-25-inteligencia-alquiler-ia-soledad-dependencia %})** — La IA no nos aísla por fría, sino por complaciente. Alivia la soledad momentánea, profundiza la dependencia y cobra por consumo. La evidencia y el caso paraguayo.
- **[Paraguay comprende cada vez menos lo que lee, y la IA no explica todo]({% post_url 2026-11-25-paraguay-lectura-ia %})** — La caída documentada es de comprensión lectora, no de cantidad de libros. No hay evidencia de que la IA haya causado esa caída, pero puede acelerar la sustitución de lectura profunda cuando se usa para resumir en lugar de aprender.

<!-- PILAR:5:FIN -->
> **¿2040 o 2050?** Las dos fechas conviven a propósito. **2040** es nuestro horizonte de análisis editorial (el futuro que modelamos con datos del observatorio, donde converge el cierre del bono demográfico ~2045 y el fin del superávit energético). **2050** es el horizonte oficial del Estado: el nombre del plan gubernamental (Política Energética Nacional al 2050, Decreto 2553/2024) que analizamos, no una meta que elegimos nosotros. 2040 = el futuro que proyectamos; 2050 = el futuro que el plan del gobierno promete.

---

El observatorio se actualiza con cada investigación nueva. Esta guía refleja el estado más reciente de nuestro trabajo. Si querés recibir los análisis cuando salen, el feed RSS está en [muchotexto.net/feed.xml](/feed.xml).

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "@id": "https://muchotexto.net/ia-en-paraguay/#faq",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "¿Qué es Yguazú Digital?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Es un proyecto binacional Paraguay-Taiwán para construir uno de los centros de datos de inteligencia artificial más grandes del mundo, con tres fases que van de 10 MW y 200 millones de dólares a 1 GW y 40 mil millones de dólares."
      }
    },
    {
      "@type": "Question",
      "name": "¿Tiene Paraguay una ley de protección de datos personales?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Sí. Paraguay promulgó la Ley N° 7593/2025 en noviembre de 2025, su primera ley integral de protección de datos. Entra en vigencia en noviembre de 2027, alineada con el GDPR europeo."
      }
    },
    {
      "@type": "Question",
      "name": "¿Por qué Paraguay es atractivo para centros de datos de IA?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Paraguay ofrece energía hidroeléctrica casi 100% renovable, el precio de electricidad industrial más bajo de Sudamérica (0.03-0.05 USD/kWh), ubicación geopolítica estratégica y una alianza diplomática con Taiwán."
      }
    },
    {
      "@type": "Question",
      "name": "¿Qué está haciendo Paraguay con la inteligencia artificial?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Paraguay está desarrollando infraestructura de centros de datos (Yguazú Digital con Taiwán), atrayendo inversión en criptominería e IA, y aprobando legislación de protección de datos (Ley 7593/2025)."
      }
    },
    {
      "@type": "Question",
      "name": "¿Cuál es el principal obstáculo para que Paraguay sea un hub de IA?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "El principal obstáculo no es la energía (Paraguay tiene la más barata de Sudamérica) ni los acuerdos diplomáticos, sino la capacidad de transmisión eléctrica (falta una red de 500 kV nacional) y la formación de talento tech (alrededor de 400 graduados en informática por año)."
      }
    }
  ]
}
</script>

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "CollectionPage",
  "@id": "https://muchotexto.net/ia-en-paraguay/#collection",
  "name": "Observatorio de IA en Paraguay",
  "description": "Guía completa de inteligencia artificial en Paraguay. {{ n_articulos }} articulos organizados en 5 pilares: infraestructura, geopolítica, sociedad, ecosistema y futuro.",
  "url": "https://muchotexto.net/ia-en-paraguay/",
  "about": { "@type": "Thing", "name": "Paraguay", "sameAs": "https://www.wikidata.org/wiki/Q733" },
  "publisher": { "@id": "https://muchotexto.net/#org" }
}
</script>
