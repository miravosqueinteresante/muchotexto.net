# muchotexto.net — workflow editorial

## Antes de publicar un artículo (OBLIGATORIO)

Todo artículo long-form en `_posts/` debe pasar por verificación de datos antes del commit.

### Paso 0: Brief de premisa (BLOQUEANTE)

Antes de investigar o escribir, crear `research_[tema]/brief.md` con cinco respuestas:

1. ¿Quién es el lector y qué va a entender o decidir después?
2. ¿Cuál es la tesis en una frase?
3. ¿Por qué ahora? Fecha, norma, dato o debate nuevo.
4. ¿Qué 5-8 claims de alto riesgo sostienen la tesis?
5. ¿Qué fuentes primarias existen hoy?

Si falla cualquiera, el artículo se descarta o se reformula. El listado "Próximamente" es una hipótesis editorial, no un brief verificado. **Se retira en el mismo commit en que se publica el artículo:** INV-15 y `validate_publish` bloquean cualquier entrada publicada, aunque esté en texto plano y con un título distinto al del post (regresión de nov-2026).

**Regla de corrección interna:** un error de estrategia, de un borrador o de una lista interna no es un tema público. Si el gancho del artículo es "corregimos nuestro error", no se publica; se corrige en `research_*`, en la estrategia o en este archivo.

**Gate de proceso:** `python scripts/check_longform_process.py --staged` (hook) exige que todo post long-form nuevo o modificado tenga `brief.md` (solo nuevos), `research_plan.md`, `findings_*.md`, `gap_report.md` y `spotcheck.md` con contenido mínimo, y que pase `validate_publish`. En CI, `--range` exige que el manifiesto `_data/cierres.yml` registre el post como `completo` y que pase `validate_publish` (los `research_*` no se versionan). Además, cada build corre `--all`: barre **todos** los posts contra el manifiesto, sin red ni chequeo de URLs, y compara los hallazgos con `scripts/longform_baseline.txt`; bloquea hallazgos **nuevos**: la deuda histórica quedó saldada el 17-dic-2026 y el baseline está vacío (si reaparece deuda se congela ahí y se paga artículo por artículo; `--write-baseline` solo se usa a mano para actualizarlo). No valida la verdad; valida que el proceso deje evidencia.

**Fact-check del outline:** antes de redactar 2.000 palabras, un agente independiente revisa la tesis y los claims centrales contra las fuentes primarias. Si no se sostienen, se cambia el enfoque o se mata el artículo.

### Paso 1: Escribir el borrador
Redactar el artículo normalmente. Las fuentes deben citarse al pie.

**Estándar long-form (obligatorio):**

- **Estructura:** hook (2-3 oraciones; prohibido abrir con fecha o "Hoy"), TL;DR, contexto (1-2 párrafos), 4-7 H2, conclusión y Fuentes.
- **TL;DR:** `> **En resumen:**` con 3-4 bullets autocontenidos después del hook y antes del primer H2. `validate_publish` bloquea si falta, si está después del H2 o si tiene menos de 3 bullets. Se actualiza si el artículo recibe correcciones post-publicación.
- **Extensión:** 1.500-3.000 palabras; objetivo 2.000-2.500. `validate_publish` bloquea por debajo de 1.500 y advierte por encima de 3.000.
- **Frontmatter:** `layout`, `title`, `date`, `categories: articulos`, `pilar` (1-5), `tags`, `description` (≤155) y `resumen` (blurb factual). Opcionales: `seo_title` (13-43), `schema_type`, `hitos`, `glosario`, `casos`, `directorio`, `entidades`.
- **Fuentes:** mínimo 5 URLs externas específicas; 80% de nivel A/B/C (oficial/primaria, periodismo serio, papers). Nunca homepage fuera de `url_homepage_allowlist.txt`; nunca 404/410. `validate_publish` bloquea menos de 5 fuentes, homepage fuera de allowlist y 404/410.
- **Enlaces internos:** mínimo 2 contextuales además de la pilar, cada uno anclado en un hecho verificado en el artículo destino.
- **PROS/CONTRAS:** integrar argumentos a favor y en contra en al menos 2 dimensiones (económica, técnica, social, cultural, geopolítica, ambiental, filosófica), sin H2 "PROS"/"CONTRAS" y con fuentes para ambos lados.
- **AEO/GEO:** TL;DR, FAQ con 3+ preguntas, H2 descriptivos y respuestas autocontenidas; evitar H2 genéricos como "Contexto" o "Análisis".
- **Títulos y metadatos:** `title` ≤70 chars, sin `!`, sin abusar de `[X]: [Y]`; `seo_title` opcional 13-43; `description` ≤155 y sin `…`; `resumen` sin `…`.

**Fuente de datos energéticos (OBLIGATORIO consultar primero):** si el artículo menciona consumo, generación, suministro, pérdidas, clientes o tarifas de ANDE, Itaipú o Yacyretá, consultar primero la capa de datos local **antes de investigar en la web**:

```bash
python scripts/prefetch_data.py [keywords del artículo]
# Ejemplos:
python scripts/prefetch_data.py ande consumo demanda tarifa
python scripts/prefetch_data.py itaipu generacion suministro
python scripts/prefetch_data.py --list-entities          # ver entidades disponibles
python scripts/prefetch_data.py --list-indicators ande   # ver todos los indicadores de ANDE
```

El script lee `_data/datos_publicos.json` y devuelve los indicadores relevantes con su fuente y URL. **Adjuntar la salida al prompt de los subagentes de research** como contexto obligatorio antes de despacharlos.

- **`_data/datos_publicos.json`** — 224 indicadores sincronizados con trazabilidad completa (`fuente`, `url`, `metodo_extraccion`, `fecha_extraccion`, `estado_verificacion`). Ver schema en §Capa de datos local abajo.
- **datospublicos.muchotexto.net** — la versión pública navegable (energia.html, itaipu.html, yacyreta.html).

Un dato que ya está en la capa de datos NO se re-investiga en la web: se cita con su `url` de proveniencia. El dato solo se busca afuera si no está en la capa. La URL citada puede enlazar a datospublicos (página de datos) o directamente a la fuente original del indicador.

### Paso 2: Verificar datos
```
fact-check-article _posts/NOMBRE-DEL-ARTICULO.md
```
O equivalentemente: "Chequea los datos de este artículo con fuentes oficiales".

**Paso 0 (OBLIGATORIO, antes de despachar):** descargar el texto de cada URL citada y pasárselo al verificador por ruta local.
```
python scripts/fetch_sources.py _posts/NOMBRE-DEL-ARTICULO.md
```
Esto baja el contenido real a `<out>/sources/NN.txt` + `INDEX.md`. Un verificador que no abre la fuente citada marca falsos negativos (error histórico: Biggie/DATO, ABC Color 27-ago y LinkedIn "Full Digital" se marcaron UNVERIFIABLE cuando la fuente citada contenía la cita exacta). **Regla:** un claim no se marca UNVERIFIABLE si su fuente citada está descargada y la contiene. Las fuentes que no se puedan bajar (SEC, DOI, anti-bot duro) quedan marcadas en el INDEX para revisión manual.

El agente de verificación hará lo siguiente automáticamente:
1. Leer el artículo párrafo por párrafo
2. Extraer todo claim en DOS capas:
   - **Claims factuales**: números, fechas, montos, nombres de empresas, leyes, porcentajes
   - **Claims interpretativos/atributivos**: toda oración donde una fuente es el sujeto de un verbo de afirmación (sostiene, concluye, propone, usa, cita, refiere, documenta, descarta). Para estos, abrir el texto COMPLETO de la fuente y comparar la conclusión atribuida con la conclusión real de la fuente.
3. Despachar agentes de búsqueda en paralelo para verificar cada categoría contra fuentes oficiales
4. Devolver un informe estructurado: TRUE / FALSE / PARTIALLY TRUE / UNVERIFIABLE
5. Señalar correcciones necesarias con fuentes

**Checklist de atribución (sujeto-verbo), obligatorio en el informe:**
- Toda oración "X concluye/afirma/usa/cita Y" debe verificar que X existe, que el verbo es correcto y que Y está realmente en la fuente de X.
- Un claim interpretativo NO se aprueba con TRUE solo porque la fuente existe y el título coincide: hay que leer el abstract/texto completo y comprobar que la conclusión atribuida es la que la fuente realmente tiene. (Error histórico: se aprobó un claim invirtiendo la conclusión del BID porque solo se verificó la existencia del estudio, no su contenido.)
- Si el claim es una comparación del AUTOR (no atribuida a la fuente), se acepta solo si el texto la presenta como propia del autor, no de la fuente.

**Regla "el matiz opcional no existe":** toda observación del fact-checker, aunque se etiquete como "matiz", "opcional" o "no FALSE", es una corrección que se aplica antes del commit. Un número impreciso ("tres fuentes" cuando son ocho), una categorización errada ("binacional" aplicada a una comisión mixta) o una lista incompleta (omitir un ente bajo rectoría) son errores, no matices. Si el fact-checker lo señala, se corrige o se justifica explícitamente por qué no. Nunca se difiere.

**Regla de fuentes primarias locales:** pasar al fact-checker las rutas de las fuentes primarias ya descargadas (ej. `C:\Users\pc\AppData\Local\Temp\opencode\energia_site\*.txt`) con instrucción de leerlas completas antes de emitir veredicto sobre cualquier claim que las involucre. Un claim no se marca UNVERIFIABLE solo porque el agente no encontró la fuente en la web si esa fuente está disponible localmente. A la inversa, un claim marcado UNVERIFIABLE por un agente que no abrió una fuente web citada (BACN, La Nación) NO es un error del artículo si la URL ya fue validada con `check_urls.py`.

**Cruce contra la capa de datos (energía):** para claims de consumo, generación, suministro, pérdidas, clientes o tarifas, el fact-checker DEBE contrastar contra `_data/datos_publicos.json` ANTES de buscar en la web (ver §Capa de datos local). Si el indicador existe en la capa y su `estado_verificacion` es `verificado`/`revisado`, el dato se usa con su `url` de proveniencia. Si es `extraido` o `requiere_revision`, se abre la `url` original del indicador y se contrasta antes del veredicto.

**Regla de afirmaciones de voz propia (no atribuidas):** toda afirmación donde el AUTOR —no una fuente— enuncia un hecho verificable (viabilidad técnica, causalidad, idoneidad geográfica, "es viable/rentable/posible", comparaciones implícitas) se trata como claim factual: exige fuente o se elimina. La recomendación de política ("Paraguay debería…") es opinión legítima del autor; el inciso factual que la justifica ("viable en el sur de Paraguay") no lo es. (Error histórico: "calor residual viable en el sur de Paraguay" se publicó extrapolando el ejemplo nórdico de calefacción distrital, sin fuente y sin sentido técnico en un país subtropical.)

**Regla de superlativos (universo completo):** todo superlativo regional, nacional o mundial ("el más barato de la región", "el único del mundo", "ningún otro país") se verifica contra el **universo completo de la comparación**, no contra la muestra citada en el artículo. Un superlativo es un claim de completitud: exige que el autor haya descartado a *todos* los competidores relevantes. Si la muestra no es exhaustiva, se acota ("uno de los más bajos", "entre los más bajos") o se elimina. (Error histórico: "la residencia por inversión más barata de la región" se publicó comparando solo Panamá, Costa Rica, Chile y Portugal, omitiendo a Ecuador, más barato.)
**Universos canónicos para comparaciones frecuentes:**
- *Energía/tarifas*: 13 países de CIER 2025 (ver canon §Tarifas); no decir "la más barata de Sudamérica" sin la fuente CIER.
- *Data centers vs minería*: distinguir colocation comercial (1-2 MW) de criptominería (~850 MW); no mezclar.
- *Residencia por inversión*: incluir Ecuador (temporal, ~USD 48.200), Uruguay y Argentina (sin inversión mínima), Brasil, Colombia, Perú, Bolivia, México, además de Panamá/Costa Rica/Chile/Portugal.
- *HIVE*: 300 MW operativos ASIC (Tier-I) ≠ expansión de infraestructura 100 MW (capacidad sin asignar; Tier-III, 2027); "el mayor" solo dentro de su categoría.
- *Tier III*: solo Tigo (Villa Elisa) e Itaipú (Hernandarias) tienen certificación Uptime vigente en Paraguay.

### Paso 3: Corregir y commitear
1. Aplicar las correcciones indicadas por el agente.
2. **Grep global del dato corregido**: tras corregir un número, fecha, nombre o frase errónea, buscarlo en TODO el artículo (`grep`) para cazarlo en todas sus apariciones. No corregir solo la primera ocurrencia y dejar residuos.
3. **Spot-check del orquestador — OBLIGATORIO (produce artefacto)**: al recibir un informe limpio de FALSE, abrir 1-2 fuentes de alto riesgo (las que sostienen claims interpretativos) y verificar personalmente su contenido, citando la frase textual de la fuente. El resultado se escribe en `research_[tema]/spotcheck.md` (cita + veredicto por claim). `validate_publish.py` **bloquea** si falta este artefacto. No confiar ciegamente en el veredicto del subagente.
4. Solo commitear cuando el informe esté limpio de FALSE y el spot-check no detectó nada.
5. **Ejecución atómica + verificación (regla de tool calls)**: el `commit` y el `push` se ejecutan en tool calls separados y simples —no encadenar `build && validate && commit && push` en un solo bloque largo, que puede corromperse y devolverse como texto crudo sin ejecutarse—. Tras cada `commit`/`push`, verificar con `git log --oneline -1` y `git status --short` que efectivamente se aplicó. Si un commit no se refleja, reejecutarlo (es idempotente). No declarar "pusheado" sin haberlo confirmado con `git log`.

### Paso 4: Cierre de artículo (checklist obligatorio, antes de declarar "listo")

Todo esto se ejecuta **y se verifica con salida real**, no de memoria. Son los pasos que históricamente se saltaron por "dejarlos para el final":

1. **Fact-check independiente (Compuerta B) — BLOQUEANTE**: antes del commit, desplegar un agente verificador independiente (Paso 2) que lea el artículo párrafo por párrafo contra las fuentes descargadas (`fetch_sources.py`, Paso 0). El informe (TRUE/PARTIAL/FALSE/UNVERIFIABLE) se guarda en `research_*/`. **Sin informe limpio de FALSE, no se commitea.** No confundir con `validate_publish`, que solo chequea *formato*, no *verdad*. (Error histórico: el #58 se publicó saltando este paso; el fact-check post-commit encontró 2 imprecisiones que habrían entrado en el commit original.)
2. **Formato de fuentes (§5.1)**: cada entrada de "Fuentes" apunta a la **URL del artículo concreto**, no a la homepage del medio. `validate_publish.py` lo trata como **error bloqueante** desde el 24-nov-2026. Excepción legítima: homepage oficial cuando esa página ES la fuente primaria y el dominio está en `scripts/url_homepage_allowlist.txt`.
3. **Atribución de cada fuente/entrevista**: toda cita o mención de un medio/entrevista tiene una **URL específica verificada**. Una etiqueta semilla (nombre de una radio, hashtag, medio sin URL) NO es fuente hasta que una URL concreta la verifique. Si no se encuentra la URL, la cita se elimina o se reatribuye al medio que sí la publicó.
4. **`check_urls`**: todas las URLs externas responden (200 OK, o 403 anti-bot incluido en `scripts/url_403_allowlist.txt`). Un 403 fuera de la allowlist queda como **warning revisable**; ninguna fuente 404/410.
5. **`validate_publish`**: sin errores ni warnings bloqueantes (TL;DR, frontmatter, extensión, fuentes, superlativos, meta, FAQ, links internos) **y con los artefactos de cierre presentes**: `research_[tema]/` con `research_plan.md`, `findings_*.md`, `gap_report.md` y `spotcheck.md`. El gate `check_cierre` bloquea el commit si falta alguno — los pasos de verificación se demuestran con artefactos, no dependen de la disciplina de nadie. El gate de enlaces exige **2 enlaces internos contextuales como mínimo, además de la pilar**; un path suelto a `validate_publish.py` ya no pasa en silencio (se trata como `--check`). La cobertura del observatorio se declara en `_data/observatorio.yml`: cada superficie debe ser `updated` (con la URL del artículo) o `n/a` (con motivo); `check_observatorio.py` bloquea si falta la entrada, si una `updated` no contiene la URL o si una `n/a` no explica por qué. Si el artículo declara `entidades: [slug]` en el front matter, `entidades` no puede quedar en `n/a`: el gate exige `updated` y que la página de entidad contenga la URL. Para auditar o backfillear artículos anteriores: `python scripts/audit_observatorio_coverage.py` (read-only) y `python scripts/backfill_observatorio.py --apply` (genera solo entradas faltantes desde evidencia real). El registro `_data/enlaces_internos_excepciones.yml` está vacío desde el 11-dic-2026: las dos deudas históricas (e-commerce y investor-pass) se cerraron corrigiendo los artículos —TL;DR, extensión, fuentes específicas y segundo enlace contextual—, no borrando la excepción. Una excepción solo se retira cuando el post ya cumple el gate; `--check-internal-links` falla si queda obsoleta.
   - **Gate de proceso (hook + CI):** el hook local exige los artefactos con contenido mínimo; CI exige manifiesto `completo` y `validate_publish` sobre los posts cambiados, y además corre el barrido `--all` con ratchet: el baseline de `scripts/longform_baseline.txt` está vacío desde el 17-dic-2026 y cualquier hallazgo nuevo bloquea el deploy. No se puede omitir con `--no-verify` porque el deploy queda bloqueado.
6. **`build_derived` + `audit_consistency`**: verdes.
7. **Observatorio actualizado**: pilar enlaza el artículo, `llms.txt`, `entidades/` regeneradas si toca entidad (declarar `entidades: [slug]` y agregar el vínculo curado en `manual_articles`), `directorio/` si el artículo aporta una entrada nueva.
8. **Registro local de estrategia (opcional, no gate)**: si el editor mantiene `estrategia-seo-unificada-muchotexto.md` al día, puede actualizar §3.2, §16, §17 y §19. No se exige para publicar: el contrato vinculante es este archivo y `validate_publish.py`.
9. **Build + commit + push** atómico, con verificación post-commit.

### Reglas editoriales no automatizables

Estas no las puede verificar el validador, pero son obligatorias para el editor:

- **Calidad de fuentes:** al menos 80% de las fuentes deben ser nivel A/B/C (oficial/primaria, periodismo serio, papers). Las homepages y la prensa de nicho no reemplazan la fuente primaria.
- **PROS/CONTRAS:** integrar argumentos a favor y en contra en al menos 2 dimensiones y con fuentes para ambos lados; no usar H2 "PROS"/"CONTRAS".
- **Auditoría retrospectiva:** cada 5 artículos nuevos, re-auditar los 5 más antiguos no auditados contra sus fuentes originales. Se registra en `_planning/` o en el research correspondiente; no es un gate automático.

### Regla de escape
Si un dato es inverificable pero viene de una fuente primaria citada en el artículo y esa fuente es confiable (ABC Color, ANDE, DNCP, IPS, MITIC, BACN, etc.), se puede mantener con la atribución explícita.

## Auditor de consistencia (fuente única de verdad)

Principio: **un dato canónico = una única fuente de verdad**. Todo lo que sea lista, conteo o relación se deriva de su fuente; las superficies no guardan copias literales.

Verificar localmente antes de commitear un cambio que toque el observatorio:

```bash
python scripts/audit_consistency.py          # informe legible; exit 1 si hay hallazgos
python scripts/audit_consistency.py --json   # salida para CI
```

**Mapa de fuentes (quién deriva de quién):**

| Dato canónico | Fuente única | Consumidores que DEBEN usar la expresión dinámica |
|---|---|---|
| Entidades / nodos | `_data/entities.yml` | `_layouts/home.html`, `_includes/grafo-observatorio.html`, `ia-en-paraguay.markdown`, `llms.txt` |
| Normas / leyes | `_data/leyes.yml` | `radar-legislativo.markdown` |
| Fuentes de noticias | `_data/fuentes.yml` | `_layouts/home.html`, `about.markdown`, `como-trabajamos.markdown`, `llms.txt` |
| Indicadores | `_data/datos_publicos.json` | `_includes/datos-verificados.html`, `llms.txt` |
| Artículos long-form | `_posts/` (categoría `articulos`) | `ia-en-paraguay.markdown` |
| Entidades ↔ grafo | `build_entities.py` | `grafo.json` (nodos == entidades) |

**Invariantes que verifica el auditor:** (INV-1) cada consumidor usa su expresión dinámica; (INV-2) `entities.yml` == nodos de `grafo.json`; (INV-3) la capa de datos tiene indicadores; (INV-4) `pulso_diario.py` lee `_data/fuentes.yml`; (INV-5) conteo de análisis; (INV-6) los documentos internos están en el `exclude:` de `_config.yml`; (INV-7) todo `post_url` resuelve; (INV-8) la pilar enlaza todos los análisis; (INV-9) `_data/fuentes.yml` y el fallback inline de `pulso_diario.py` coinciden; (INV-10) ningún documento trackeado en la raíz se publica sin estar excluido o ser página con front matter; (INV-11..14) hitos, términos de glosario, casos y entradas de directorio declarados en artículos son válidos; (INV-15) ningún artículo publicado figura bajo 'Próximamente' en la pilar (detecta `post_url` **y texto plano** por solapamiento de tokens, aunque el título de trabajo haya cambiado); (INV-16) el título del enlace en la pilar coincide con el `title` del post; (INV-17) `llms.txt` enlaza todos los análisis con el título correcto; (INV-18) todo artículo de análisis lleva FAQ schema (`FAQPage`); (INV-19) todo artículo de análisis enlaza a la página pilar (`/ia-en-paraguay/`); (INV-20) `description`/`resumen` no terminan en `…`.

**Regla:** se deriva lo que es lista, conteo o relación; se cura lo que es juicio, redacción o interpretación — pero en una sola fuente. Al agregar una superficie nueva con un conteo derivable, declararla en `CANON` dentro del auditor.

**Estado:** read-only, **bloqueante en CI** (paso "Validar y preparar datos" del workflow, corre en todo build antes de Jekyll). Si hay hallazgos, cancela el deploy. Prueba de detección: `scripts/selftest_auditor.py` (rompe INV-1/INV-9/INV-10/INV-11..15 y confirma exit 1; corre en CI). Antes vivía en `_planning/`, que está en `.gitignore`, así que no existía en un checkout limpio.

**Superficies derivadas:** `scripts/build_derived.py` (motor único) genera cronología, glosario, casos de uso y directorio desde el front matter de los artículos (`hitos`, `glosario`, `casos`, `directorio`) más su seed. También regenera las listas de artículos de `llms.txt` (entre `<!-- ARTICULOS:INICIO/FIN -->`) y de `ia-en-paraguay.markdown` (entre `<!-- PILAR:N:INICIO/FIN -->`, una por pilar) desde el campo `pilar` de cada post: agrupadas por pilar (1-5) y ordenadas por fecha. La pilar usa además `title` + `resumen` del front matter (`resumen` es el blurb factual de la pilar, distinto de `description`, que es la meta SEO y puede ser un teaser con `…`). **Estas listas no se editan a mano; se editan `pilar` y `resumen` en el front matter del post y se corre `python scripts/build_derived.py`.** Lo curado a mano en la pilar es solo "Empezá por acá", "Próximamente", las intros por pilar y el FAQ. "Próximamente" no se deriva, pero sí se vigila: INV-15 (CI) y `validate_publish` (hook y `--check`) bloquean entradas ya publicadas. Sus tests (`scripts/test_build_derived.py`, 22 casos; `scripts/test_validate_publish.py`, 6 casos) corren en el mismo paso de CI.

## Capa de datos local (muchotexto.net ↔ datos-publicos)

El repo hermano `miravosqueinteresante/datos-publicos` (dominio `datospublicos.muchotexto.net`) es la **infraestructura de datos verificables** del ecosistema: extrae indicadores de ANDE (75), Itaipú/ONS (135) y Yacyretá/EBY (14) con trazabilidad completa. `scripts/sync_datos.py` los descarga en cada build y escribe `_data/datos_publicos.json` (con fallback a snapshot commiteado: si la red falla, el build no se rompe).

**Schema de cada indicador en `_data/datos_publicos.json`:**

```
id, entidad, entidad_id, indicador, valor, unidad,
fecha_inicio, fecha_fin, fuente, documento, url,
fecha_publicacion, fecha_extraccion, metodo_extraccion, estado_verificacion
```

**Ejemplo:** `indicador: consumo_total`, `valor: 29418.538`, `unidad: GWh`, `entidad_id: ande`.

**Uso en artículos:**
- Un dato que está en la capa se cita con su `url` de proveniencia, sin re-investigar en la web.
- Estados de verificación: `verificado` / `extraido` / `revisado` / `en_conflicto` / `obsoleto` / `requiere_revision`. Un indicador `extraido` o `requiere_revision` se contrasta contra la fuente original antes de usarlo.
- El dato sin importar su origen en el repo hermano: si cambia ahí, se actualiza solo en el próximo build.

**Para cruzar en fact-check:** `_data/datos_publicos.json` es fuente local de verificación rápida para claims de energía (consumo, demanda, pérdidas, clientes, tarifas, generación, suministro). El veredicto se emite contra la `url` original del indicador si el estado lo requiere.

**Canon de datos (dos capas, sin conflicto):**
1. **Serie del conector** (generación, suministro, pérdidas, clientes, consumo) → se sincroniza desde datos-publicos; NO se edita a mano.
2. **Canon editorial verificado** (tarifas GCIE e IA, timeline de decretos, proyección Ceare, distinciones, consumo por categoría) → vive en `_data/energia.yml` contra AGENTS.md; se re-verifica cada 30 días (última: 8-dic-2026; próxima: 7-ene-2027).

**Entidades energéticas con datos:** `ande`, `itaipu`, `yacyreta` tienen `datos_url` en `_data/entities.yml` y sección "Datos verificados" en sus páginas. Para crear/editar la página de una entidad, regenerar con `python scripts/build_entities.py` (nunca a mano). Cada entidad declara `schema_type` (`Person`, `GovernmentOrganization`, `Organization`, `Corporation`, `CollegeOrUniversity`, `Country`) y, cuando existe una URL oficial verificada (200), `url_oficial`, que se publica como `sameAs` en el JSON-LD junto con un `BreadcrumbList`. Los campos son opcionales con fallback `Organization`, pero una entidad nueva debería incluirlos.

**Re-verificación sistemática del canon:** los claims críticos y volátiles viven en `scripts/canon_verificacion.yml` con su fecha de verificación y caducidad. `python scripts/audit_canon.py` lista los vencidos (exit 1 si los hay). Al re-verificar un claim, actualizar su `fecha_verificacion` ahí.

## Política editorial de IA (alineada con como-trabajamos.markdown)

- La IA es asistente en los artículos long-form: el editor humano decide, verifica y firma antes de publicar.
- **Artículos long-form**: si la IA intervino de forma significativa en investigación o redacción, el artículo lleva al pie la fórmula: "Artículo elaborado con la asistencia de inteligencia artificial y supervisado por el editor humano de muchotexto.net." Si el uso incidió en contenido factual, indicar qué parte del proceso fue asistido.
- **Pulso y Editorial**: se generan y publican automáticamente con el modelo nombrado. La revisión humana es **posterior el mismo día**; no se presentan como “supervisadas antes de publicar”. Si se detecta un error, se corrige o se retira. El FAQ automático sigue la misma lógica: se genera desde el texto y se revisa después.

### Política de cierre long-form (decisión 24-nov-2026)

- **Artefactos crudos:** `research_*/` sigue siendo local y no se versiona (incluye `sources/` con material descargado). Lo que se versiona es un manifiesto de cierre `_data/cierres.yml` con: artículo, `research_dir`, estado (`completo`/`parcial`/`legacy`), fecha y faltantes. Se genera con `python scripts/build_cierres.py`; CI valida cobertura con `python scripts/test_cierres.py`. `validate_publish` resuelve `research_dir` desde el manifiesto, así que los alias históricos son válidos si están declarados. Los `findings` crudos no se publican.
- **Legacy:** al 5-dic-2026, el manifiesto tiene 64 análisis con cierre completo, 0 parciales y 0 legacy. No se inventan artefactos retroactivos. Si reaparece un parcial, se backfillea con `gap_report.md` y `spotcheck.md`; un legacy se marca con motivo y exige un cierre resumido antes de una nueva edición.
- **Fuentes:** 404/410 y URLs de homepage son errores bloqueantes en `validate_publish`. Excepción: homepage oficial cuando esa página ES la fuente primaria y el dominio está en `scripts/url_homepage_allowlist.txt`.
- **Alcance del gate:** el cierre y la cobertura del observatorio se exigen a cualquier artículo long-form que se modifique, no solo a los nuevos. Los artículos `legacy` pueden publicar una edición con un cierre resumido y una razón explícita.
- **Automatizaciones:** Pulso/Editorial no requieren aprobación previa; FAQ no requiere aprobación previa si solo agrega schema derivado del texto. Cualquier cambio de prosa generado por un bot sí requiere revisión humana antes de publicar.
- **Editorial Diario — lógica de fechas y fallback (29-nov-2026):** el script `scripts/editorial_diario.py` busca el **Pulso Paraguay más reciente disponible** si el Pulso del día no existe (por delays de GitHub Actions). La selección se hace por **fecha del filename**, nunca por `mtime`: en un checkout limpio de GitHub Actions todos los archivos comparten `mtime` y ordenar por él elegía sistemáticamente el Pulso más viejo (el 27 y 28 eligieron el del 25; el 29 eligió el del 26). El post se fecha con la **fecha del Pulso analizado**, nunca con la hora de ejecución: el cron (`0 0 * * *` = 21:00 PYT del día anterior) suele atrasarse varias horas y cruzar la medianoche local, y fechar por ejecución saltaba el día. El backdated y la sobrescritura de re-runs se evitan con la selección correcta del Pulso, idempotencia y no sobrescritura, no cambiando la fecha. Hay tope de antigüedad de **2 días** medido contra la hora real: si el Pulso es más viejo, el workflow **falla** en vez de publicar silenciosamente datos rancios. Es idempotente: si ya existe la Editorial para esa fecha de contenido, no llama a la API ni sobrescribe un archivo existente. Además, garantiza al menos **2 enlaces internos** (`{% post_url … %}`) con anclajes descriptivos extraídos del front matter de los posts existentes, y limpia la `description` para que no termine en `"…"`. El cron del workflow `editorial-diario.yml` se ajustó a `0 0 * * *` (00:00 UTC = 21:00 PYT del día anterior) para correr después del Pulso (12:00 UTC = 09:00 PYT, sin horario de verano). Si el Pulso del día no se publicó, se puede disparar manualmente con `gh workflow run pulso-diario.yml` (verificado el 29-nov-2026, run `46285954405`). El generador de Pulso sigue sin dedup: un dispatch manual con el cron programado aún pendiente puede crear dos ediciones con la misma fecha; la Editorial elige una de forma determinista por filename. Tests: `python -m unittest discover -s scripts -p "test_editorial_diario.py"`.
- **Prohibido**: ingresar información confidencial, datos personales de fuentes o borradores de contenidos inéditos en herramientas de IA comerciales. Solo herramientas autorizadas (listadas en como-trabajamos.markdown).
- **Política de revisión**: revisar esta política cada 90 días o al incorporar un modelo/herramienta nueva.

**Recordatorio de mantenimiento:** próxima revisión de la política de IA: 22 de febrero de 2027.

## Conteos canónicos y documentos locales

`python scripts/site_counts.py` define los cuatro universos que no deben mezclarse:

- **posts:** todos los archivos de `_posts/`.
- **articulos:** posts con `categories: articulos`.
- **con_pilar:** artículos con `pilar` 1-5.
- **analisis:** `con_pilar` menos `NON_ANALYSIS` (bienvenida y ensayo de fútbol).

La página pilar usa el conteo dinámico de `con_pilar`; por eso puede diferir del total de análisis del observatorio. No hardcodear estos números en páginas ni artículos.

`estrategia-seo-unificada-muchotexto.md` es un **documento local de referencia**. Está en `.gitignore`; no se commitea ni cuenta como entregable del repo. **Las reglas vinculantes de long-form son las de este archivo y las que ejecuta `validate_publish`; la estrategia no se lee en CI.** El hook local `.git/hooks/pre-commit` ejecuta `validate_publish` sobre posts staged, `check_longform_process.py --staged` y `check_observatorio --all`; CI repite el gate de proceso sobre los posts cambiados y corre los tests lentos.

## Sistema visual y accesibilidad (25-nov-2026)

- **Navegación (29-nov-2026):** el menú principal se define en `_data/navigation.yml` con 6 entradas (Inicio, Observatorio IA, Entidades, Acerca de, Cómo trabajamos, Contacto) más el icono de búsqueda de `_includes/header.html`. `/glosario/` **no se reincorpora al menú**: queda en el pie (`_includes/footer.html`), la home, la pilar, `llms.txt` y las fichas de entidad. `Cómo trabajamos` no se duplica en el pie. Cambio verificado en `ffe91d4`.
- **Paleta:** cobre `#C08A4E` para links, foco y estados activos; oliva `#A3B18A` para datos verificados/positivos; pizarra `#7A9CB5` para metadata y tags, con `--meta-text: #A8C0D4` cuando el fondo está tintado. Neutros para superficies, texto y bordes. **No usar cian** ni nuevos acentos decorativos.
- **Tipografía y motion:** `text-wrap: balance` en títulos, `text-wrap: pretty` en cuerpo; sin pulsos/loops decorativos; `prefers-reduced-motion` global; `:focus-visible` en cobre.
- **Hairline Hub:** `assets/js/hairline-hub.js` es un bundle local MIT de `@lucasmarkes/hairline` (solo Hub), cargado únicamente en el home, con `aspect-ratio: 5/4`, 300 px desktop / 220 px móvil. No cargar el paquete completo ni usar CDN.
- **Contraste:** badges y tags tintados deben mantener ≥4.5:1; los enlaces dentro de prosa y el banner de cookies van subrayados, no solo con color.
- **Headers:** `X-Frame-Options` no se puede setear por `<meta>`; no reintroducirlo. HSTS/CSP headers reales requieren CDN o hosting con headers.

## Categorías de error más frecuentes (verificar con especial atención)

- **Números de leyes**: verificar número y año en BACN (www.bacn.gov.py)
- **Capacidades en MW y tipo de infraestructura**: HIVE tiene 300 MW Bitcoin ASIC (Tier-I), NO GPU. La expansión de 100 MW en Yguazú es infraestructura sin asignar (minería/AI/HPC), no una “expansión GPU”
- **Empleo en data centers**: 20-50 personas por 100 MW, no 60-100
- **CAPEX hardware IT**: 60-70% del total, no 40-50%
- **Certificaciones Tier III**: existen en Paraguay (Itaipú, Tigo, Telefónica)
- **Fechas de hitos corporativos**: verificar con comunicados oficiales de la empresa, no con prensa
- **Cifras de empleo**: cruzar datos de IPS con claims de cámaras sectoriales
- **TL;DR long-form**: todo artículo con `categories: articulos` debe llevar `> **En resumen:**` con 3-4 bullets después del hook y antes del primer H2. No alcanza con `resumen` en el front matter ni con un párrafo "En una frase".
- **Títulos long-form**: `title` es el H1; no truncarlo a 43 chars (error del barrido SEO de oct-2026). Límite 70 chars de `validate_publish`. Si hace falta acortar el `<title>`, usar `seo_title` opcional (13-43 chars, único, keyword-first); no reemplaza el H1. El clamp 13-43 aplica solo a Pulso/Editorial.
- **URLs de artículos**: el `permalink` del front matter manda; `build_derived.py` y `build_entities.py` lo respetan. Si un post tiene hora cercana a medianoche con offset, Jekyll puede correr el día al construir en UTC: fijar `permalink` o usar mediodía local. Los enlaces internos nunca se escriben a mano con fecha: usar `post_url` o el `permalink`.
- **Citas en inglés**: traducir al español en el cuerpo y en el front matter. Las citas directas llevan “(traducción propia)”; los títulos de las fuentes se traducen en “Fuentes” y la URL conserva el original.

## Claims verificados (referencia para futuros artículos)

### Agrotoken y tokenización agrícola global
- **Agrotoken**: 230.000 toneladas tokenizadas (soja, maíz, trigo). Fuente: prensaeconomica.com.ar, bichosdecampo.com (2022-2025)
- **JSOY (Justoken)**: ~USD 141,75M en activos (no USD 100M). Fuente: rwa.xyz (jul 2026)
- **JSOY_OIL**: ~USD 425,15M en activos (no USD 481M). Fuente: rwa.xyz (jul 2026)
- **AgriDigital (Australia)**: 5,2M toneladas/año y USD 1.000M es dato histórico (~2019). Datos 2022: 25M toneladas, USD 6.000M+. No usar como cifra actual sin aclarar.
- **Farmway + Georgia**: USD 100M, 500 hectáreas de almendros. TRUE. Fuente: Cointelegraph (sep 2025)
- **Agrocoin**: pérdidas de USD 20M NO verificadas. Existe advertencia de FCA pero sin cifra de pérdidas confirmada.

### Seguridad en RWA / cripto
- **CertiK RWA exploits**: USD 17,9M (2023), USD 6M (2024), USD 14,6M (1S 2025). Fuente: CertiK 2025 Skynet RWA Security Report
- **Olympix**: 90% de smart contracts explotados habían sido auditados. TRUE. Fuente: blog.olympix.ai (múltiples artículos 2025-2026)
- **USDR**: perdió ~50% de su valor en horas (oct 2023). TRUE. Fuente: CoinDesk, The Block, Decrypt
- **UST/LUNA**: ~USD 40.000-45.000M destruidos en una semana. TRUE (la magnitud es correcta; el artículo dice "3 días", las fuentes dicen "una semana"). Fuente: Bloomberg, Wikipedia
- **Mt. Gox**: ~USD 473M perdidos (el artículo dice USD 450M, aproximación razonable). Fuente: Wikipedia, Bloomberg
- **Zoth**: USD 8,4M perdidos por clave de administrador comprometida (mar 2025). TRUE. Fuente: Zoth security report, Halborn, QuillAudits

### Paraguay: datos demográficos y económicos
- **Teléfono móvil**: 94% de personas tiene móvil — VERIFICAR. DataReportal 2026: 134% de penetración (conexiones, no personas). INE Paraguay 2025: 99,3% de hogares tiene acceso a algún TIC.
- **Internet**: 84% — PARTIALLY TRUE. DataReportal 2026: 83,1%. INE 2025: 85,4% (población 10+ años).
- **Pago con QR**: 64% de paraguayos. TRUE. Fuente: Pay Meeting 2025 / CPMP
- **MITIC trámites en línea**: "más de 400" — NO VERIFICADO directamente
- **Cooperativas**: 600 activas / 1,8M socios / 51% PEA — PARTIALLY TRUE. DGRV dice "800+ cooperativas, 1,8M socios, 51% PEA". INCOOP 2023: 649 cooperativas, 1,96M socios.
- **Exportación de soja**: 4.º exportador mundial (NO 6.º). 6.º productor mundial. Fuente: MercoPress 2024, UNDP, USDA 2026, WITS World Bank
- **Distritos sin presencia bancaria**: "30% de distritos >2.000 hab." — NO VERIFICADO
- **Cobertura internet**: 74% rural / 86% urbana. TRUE. Fuente: Internet Society Pulse 2024, INE 2024 (73,7% / 86,2%)

### Regulación financiera comparada
- **FCA sandbox UK**: "75% completaron pruebas, 90% obtuvieron autorización" — NO VERIFICADO

### HIVE Digital Technologies (datos verificados con fuentes oficiales)
Fuentes: HIVE FY2026 Earnings Release (jun 2026), HIVE Q2 FY2027 (9-nov-2026), HIVE Operations Paraguay page, HIVE homepage, Columbia University/NIPS announcement (jun 2026).

- **Capacidad operativa**: ~300 MW en Paraguay a noviembre 2026, distribuidos en:
  - Yguazú Fase 1: completada junio 2025 (no abril)
  - Yguazú Fase 2: completada principios de septiembre 2025
  - Valenzuela (100 MW): completada 10 de noviembre de 2025
  - NOTA: HIVE hoy rotula “Paraguay 3.0 / Yguazú Phase 3” a la nueva expansión, mientras el 10-K llamó “Phase 3” a Valenzuela. Evitar “Valenzuela Fase 3” en texto público.
- **Expansión de infraestructura 100 MW** (NO es “expansión GPU”): subestación en construcción en Yguazú. La capacidad está sin asignar entre minería, AI y HPC. Energización prevista Q4 2026 (deslizada de septiembre; no confirmada al 23-nov-2026). Data center Tier-III: H2 2027.
- **PPAs Paraguay**: los contratos de Yguazú y Valenzuela vencen el 31-dic-2027; la continuidad depende de renegociación. La empresa aspira a 1.000 MW condicionada a extensión de contratos.
- **Total plan Paraguay**: 400 MW (~74% de huella renovable global de ~540 MW).
- **Modelo de negocio**: DUAL (no "migración"). FY2026: minería Bitcoin $278.3M (93.5% revenue) + HPC/AI cloud $19.5M (6.5%).
- **BUZZ AI Cloud**: lanzado 18 de marzo de 2026 en Asunción, en data center Tier III de Tigo Paraguay.
- **Inversión**: adquirió sitio Yguazú (Bitfarms) por USD 56M en enero 2025. Revenue FY2026: $297.8M (+158% YoY).
- **Ubicación**: Yguazú (no "Colonia Iguazú").
- **Empleo**: sin cifra oficial verificable. Referencia de industria: 20-50 personas por 100 MW.

### Data centers e impacto local (datos verificados ago 2026)
Fuentes: HIVE FY2026 Earnings, HIVE Paraguay operations page, JLARC 2024, Bitfarms SEC filings.

- **HIVE timeline**: adquisición Yguazú enero 2025, construcción 300 MW completada jun-nov 2025. NO usar "noviembre 2024" como fecha de inicio.
- **HIVE sede**: operativa en San Antonio, Texas. Listada en TSX (Canadá) y Nasdaq. No es "empresa canadiense" en sentido operativo.
- **HIVE empleo construcción**: 800-1.500 trabajadores temporales durante 6 meses (estimación sectorial, sin cifra oficial).
- **Bitfarms salida de Paraguay**: vendió Yguazú enero 2025, completó salida enero 2026 con venta de Paso Pe (70 MW, hasta USD 30M). NO decir "abandonó el país en enero 2025".
- **Subestación Yguazú**: 200 MW (sobredimensionada al doble de Fase 1). Ubicada en Yguazú, NO en Valenzuela.
- **Infraestructura de data centers**: privada y dedicada. Sin evidencia de beneficio a red eléctrica residencial o conectividad local en Yguazú/Valenzuela.
- **Loudoun County, Virginia**: 200+ DCs. USD 733M en impuestos a la propiedad (JLARC 2024). 38% del Fondo General. NO usar "45% de ingresos" ni "USD 600M".
- **Irlanda**: 23% consumo eléctrico de DCs en 2025 (20% en 2023). Moratoria CRU 2021-2025. NO usar "EirGrid impuso moratoria" ni "hogares rurales" (son urbanos).
- **Paraguay regulación DC**: sin regulación específica. Ley 294/1993 de EIA aplica genéricamente, nunca aplicada al sector. Sin cuotas de contratación local ni obligaciones de beneficio comunitario.
- **Consumo intensivo ANDE (ago 2026)**: 41 empresas registradas en el GCIE (criptominería/blockchain), 943,8 MW de potencia reservada contratada (~13,5% de la potencia de Itaipú que corresponde a Paraguay, 7.000 MW — NO de la energía anual). La IA/nube/HPC se contabilizan aparte desde la Res. 52552/2026. ANDE proyecta ingresos de ~USD 350M en 2026 (+18,6% interanual). Fuente: ABC Color Negocios, 3-ago-2026.

### Energía, clima y deforestación (datos verificados ago 2026)
Fuentes: Wikipedia (Electricity sector in Paraguay), Banco Mundial CCKP, Global Forest Watch, Itaipú Binacional, ANDE, ABC Color.

- **Matriz eléctrica**: 99,998% renovable en 2024. Composición: Itaipú 86%, Yacyretá 11%, Acaray 3%. Térmica: 0,002%.
- **Capacidad instalada**: ~8.760 MW disponibles para Paraguay. Itaipú 7.000 MW (80%), Yacyretá ~1.550 MW (18%), Acaray 210 MW (2%). NO usar cifras de Wikipedia en inglés para Yacyretá — la mitad paraguaya real es ~1.550-1.600 MW (fuente: ANDE/ABC Color 2025-2026), no 900 MW.
- **Concentración**: Itaipú + Yacyretá = 97% de la capacidad hidroeléctrica en una sola cuenca (Paraná).
- **Sequía 2019-2022**: Paraná en mínimo histórico de 77 años. Generación Itaipú cayó 35,6%: 103,1 TWh (2016) → 66,4 TWh (2021).
- **Embalse Itaipú**: capacidad de ~1 mes de caudal promedio. Esencialmente represa de pasada.
- **Deforestación 2000-2020**: 6,3M ha perdidas (25,8% de cobertura). Concentrada en Chaco (Boquerón, Alto Paraguay).
- **Emisiones electricidad**: ~0,01 MtCO2e/año. LULUCF (deforestación): 28-52 MtCO2e/año. Total país: 75-98 MtCO2e/año. Paraguay es EMISOR NETO.
- **Paraguay no tiene**: parques solares utility-scale, parques eólicos, biomasa eléctrica significativa. Cero diversificación renovable no hidro.
- **Ley 7599**: promulgada en diciembre de 2025 (NO 2024). Abre sector eléctrico a inversión privada. Decreto 6034 de mayo 2026: habilita 6 fuentes renovables (solar, eólica, biomasa, biogás, geotermia, almacenamiento) + las figuras de autogenerador, cogenerador, generador, exportador y gran consumidor. NO usar "prosumidor": el término no aparece en la ley ni en el decreto (verificado contra textos oficiales en energia.paraguay.gov.py).
- **NDC 3.0**: presentada noviembre 2025. Meta: 20% reducción bajo BAU para 2030/2035 (10% incondicional + 10% condicional, USD 24.000M financiamiento externo).
- **Demanda eléctrica**: crecimiento a dos dígitos (ANDE: +5,7% 2022, +12,4% 2023, +18,5% 2024, +12,5% 2025, +16% acumulado a octubre 2026; +17,9% fue a agosto). El mínimo anual reciente es 12,5% (2025), no 12%. NO usar 5-8% como ritmo actual ni presentar el parcial de un trimestre como cierre anual.

### Fuentes primarias paraguayas — verificación obligatoria

### Ley 6822 — servicios de confianza (verificado 29-nov-2026)
Fuentes: Digesto Legislativo, MEF, SILPY, BACN y La Nación (4-ene-2022).

- El número oficial es **Ley 6822/2021**: sanción 01-dic-2021, promulgación 30-dic-2021 y publicación en la Gaceta Oficial Nº 2 el 04-ene-2022. El Digesto Legislativo fija "Número de Norma: 6822/2021" y el MEF rotula la ficha "Ley N° 6822/2021 de los servicios de confianza para las transacciones electrónicas". BACN no incluye el año en el título.
- **NO usar `6822/2022`**: esa denominación aparece en prensa como "proyecto de Ley N° 6.822/2022", objeto del veto parcial, no como la norma promulgada. Corregido en `_data/leyes.yml`, `_data/entities.yml`, `_data/cronologia-seed.yml` y el artículo de gobierno digital.
- En la cronología, el hecho ubicado en 2022 es la **publicación** en Gaceta; la promulgación ocurrió en 2021. No decir "Paraguay promulga la ley en 2022".

### Demografía y economía (datos verificados ago 2026)
Fuentes: INE Paraguay, Banco Mundial, BCP, ABC Color.

- **Población**: 6.460.159 (2026, INE Revisión 2025), proyección ~6,9M (2040, INE Revisión 2024), 7,1M recién en 2050. NO usar 7,2-7,5M para 2040. Edad mediana: 29,4 años.
- **Fecundidad**: 1,90 hijos por mujer (2026; 1,92 en 2025) → 1,72 (2050), INE Revisión 2025. Por debajo del nivel de reemplazo (2,1). NO usar 1,7-1,8 (dato desactualizado).
- **Bono demográfico**: sin fecha oficial consolidada. Proyecciones recientes: INE ~2050, UNFPA ~2054, estudios citados por ABC ~2045. Presentar como estimación divergente, nunca como fecha fija.
- **Urbanización**: 69% (Censo 2022), proyectado ~78-80% (2040).
- **PIB per cápita**: ~USD 9.300–9.900 nominal (2026); MEF/BCP reporta USD 9.324,53 en el Panorama Ago 2026. Proyección 2040: USD 14.000-17.000. NO usar USD 5.900 (dato 2022-2023).
- **HCI (Capital Humano)**: 0,528 (Banco Mundial 2020). El más bajo entre pares regionales (Uruguay ~0,60, Chile ~0,65, Costa Rica ~0,63).
- **Informalidad laboral**: 60,1% (2025) y 62,5% (2024), según INE. NO usar una cifra fija sin especificar fuente y período.
- **Exportaciones**: soja y carne siguen dominando, servicios digitales en crecimiento bajo maquila.

### Itaipú — Anexo C y negociaciones (datos verificados ago 2026)
Fuentes: ABC Color, El Nacional, ANDE.

- **Suspensión**: 1 de abril de 2025 por escándalo de espionaje ABIN (Brasil espió a funcionarios paraguayos).
- **Reanudación**: noviembre 2025, tras entrega del informe confidencial brasileño. Confirmado por Félix Sosa (ANDE).
- **Estado actual (8-dic-2026)**: conversaciones reanudadas pero sin nuevo Anexo C firmado. El acuerdo tarifario 2024-2026 (USD 19,28/kW-mes) vence el **31-dic-2026**; al 8-dic-2026 no hay renovación, prórroga ni nuevo acuerdo. Paraguay y Brasil acordaron una nueva ronda en Brasilia el **16-dic-2026** (Lula-Alliana, 4-dic) y la intención declarada es definir la tarifa antes de fin de año, con el Anexo C en 2027. La declaración de Peña (La Nación, 4-oct-2026) es histórica: fue destituido el 6-nov-2026.
- **NO decir** "congelada desde abril 2025" ni "Anexo C vence en 2027". Lo congelado fue hasta noviembre 2025; lo que vence es el acuerdo tarifario, no el Anexo.
- **Ingresos de Paraguay por Itaipú (tarifa 2024-2026)**: **USD 1.250 millones/año** = **280 regalías + 650 inversión social + 265 compensación por cesión de energía + 53 utilidades de capital/ANDE**. Fuente: anuncio oficial 9-may-2024 (Presidencia/Itaipú; Diario HOY, Última Hora, MRE). Es una **proyección**: lo efectivamente percibido en 2024 fue **USD 880,9M** (EEFF margen brasileña, ÚH 13-abr-2025); las transferencias directas al Estado bajo el Anexo C (regalías + cesión + pagos ANDE) sumaron **USD 549M**.
- **NO usar** "USD 1.000 millones" (= 315 + 650, error aritmético) ni el desglose "315 regalías + 650 inversión social y compensación" (fusiona dos componentes y omite 265 + 53). Las regalías oficiales son **280**, no 315,1 (esa variante es de prensa sin fuente primaria).
- **La pérdida del 60% NO tiene cifra oficial**: el 60% es la caída de la *tarifa* (el servicio de deuda representaba el 60% del costo de Itaipú en 2019, FMI), **no** el 60% de los ingresos paraguayos. **NO usar "USD 600M" ni "USD 750M"** como pérdida. Si hace falta un número: "más de USD 650M" atribuido a ABC Color (1-jun-2025).

### Fibra óptica y conectividad (datos verificados ago 2026)
Fuentes: MITIC, BID, DPL News.

- **Red Nacional de Fibra Óptica**: financiada con préstamo BID de USD 130M (2019). Etapa 1 completada (~2020-2021): unificación de redes de Copaco, ANDE, Interior, Hacienda, MITIC. Etapa 2 en ejecución.
- **NO decir** "no está construido" ni usar USD 47,9M como presupuesto (esa cifra corresponde a otro componente).
- **Cables submarinos**: Paraguay no tiene acceso directo. Depende de fibra terrestre a través de Brasil y Argentina. Sin proyecto confirmado de conexión internacional propia.

Para cualquier dato sobre Paraguay, el fact-checker DEBE consultar:
- Wikipedia en español (no solo en inglés): https://es.wikipedia.org/
- ANDE (portal y noticias): https://www.ande.gov.py/
- BACN (leyes): https://www.bacn.gov.py/
- MADES (clima/ambiente): http://www.mades.gov.py/
- ABC Color (secciones Tecnología, Economía, Nacionales): https://www.abc.com.py/
- La Nación: https://www.lanacion.com.py/
- Itaipú Binacional: https://www.itaipu.gov.py/

### Claims verificados — Paraguay 2040 (ago 2026)

Fuentes: AGENTS.md (claims pre-verificados), ABC Color, ANDE, BCP, BACN, Banco Mundial.

#### Datos demográficos y económicos
- **Población 6,5M, edad mediana 29,4 años**: TRUE. Fuente: INE Paraguay, verificado en AGENTS.md.
- **Proyección ~6,9M en 2040**: TRUE (INE Revisión 2024/2025). NO usar 7,2-7,5M: 7,1M recién en 2050.
- **Fecundidad 1,90 (2026) → 1,72 (2050)**: TRUE. Fuente: INE Revisión 2025 (1,92 en 2025). El rango 1,7-1,8 estaba desactualizado.
- **Urbanización 69% → ~80% en 2040**: TRUE. Fuente: Censo 2022, verificado en AGENTS.md.
- **Bono demográfico "2045"**: PARTIALLY TRUE. No es fecha oficial: proyecciones recientes (INE ~2050, UNFPA ~2054, estudios citados por ABC ~2045). Presentar como estimación divergente.
- **HCI Paraguay 0,528**: TRUE. Fuente: Banco Mundial 2020, verificado en AGENTS.md.
- **HCI Uruguay 0,603, Chile 0,652, Costa Rica 0,623**: PARTIALLY TRUE. Las cifras exactas del Banco Mundial 2020 son: Uruguay 0,60 (no 0,603), Chile 0,65 (no 0,652), Costa Rica 0,63 (no 0,623). El artículo usa cifras con 3 decimales que son estimaciones o de otra fuente/edición. Recomendación: usar "aproximadamente 0,60" o citar la fuente exacta.
- **PIB per cápita ~USD 9.300–9.900 (2026)**: TRUE. MEF/BCP reporta USD 9.324,53 (Panorama Ago 2026). Usar rango o cifra con fuente.
- **Proyección PIB per cápita 2040: USD 14.000-17.000**: TRUE. Fuente: verificado en AGENTS.md.
- **PIB per cápita proyectado Uruguay USD 30.000, Chile USD 28.000, Costa Rica USD 22.000**: UNVERIFIABLE con precisión. Son proyecciones a 15 años de fuentes diversas (FMI, bancos centrales, consultoras). El orden de magnitud es razonable pero no hay una fuente única que consolide estas tres cifras para 2040. Recomendación: atribuir a "proyecciones del FMI y bancos centrales" o citar fuente específica.
- **Soja y carne >40% de exportaciones totales**: PARTIALLY TRUE. Datos del BCP 2025: soja ~28%, carne ~12%, total ~40%. La cifra es correcta pero depende del año y los precios internacionales. En 2024 fue ligeramente superior al 40%, en 2023 fue inferior. Recomendación: usar "alrededor del 40%" o citar año.
- **Informalidad 60-62,5%**: TRUE. Fuente: INE (60,1% en 2025, 62,5% en 2024), verificado en AGENTS.md.
- **Exportaciones de servicios bajo maquila crecieron sostenidamente**: UNVERIFIABLE sin serie temporal concreta. Afirmación cualitativa razonable pero sin cifra específica.

#### Energía
- **~44 TWh/año generación, ~29,4 TWh consumo**: TRUE. ANDE (14-01-2026): consumo nacional 2025 = 29.419 GWh (29,4 TWh), repartido Itaipú 25.768 GWh + Yacyretá 3.081 + Acaray 570. Generación disponible ~45,5 TWh. Excedente exportado ≈35% (~15 TWh). NO usar ~15-16 TWh como consumo.
- **Crecimiento demanda a dos dígitos**: TRUE. Fuente: ANDE (oficiales: +18,5% 2024, +12,5% 2025, +16% acumulado a octubre 2026; +17,9% fue a agosto). El "21%" era un parcial del primer trimestre de 2026, no un cierre anual. NO usar 12% como mínimo ni 5-8% (desactualizado).
- **943,8 MW (41 empresas) = 13,5% de Itaipú**: TRUE como GCIE de criptominería/blockchain. Es 13,5% de la POTENCIA que corresponde a Paraguay de Itaipú (7.000 MW), NO de la energía anual. Potencia reservada contratada, no necesariamente operativa. Desde la Res. 52552/2026, IA/nube/HPC se contabilizan en un grupo propio y no dentro de estos 943,8 MW.
- **Superávit se agota 2035-2040**: PROYECCIÓN (no verificable como hecho). Es el resultado del modelo del propio artículo, no una proyección oficial.
- **Irradiación solar Chaco ~4,8-4,9 kWh/m²/día**: TRUE. Atlas Solar 2016 y estudio académico del Chaco (La Patria, datos NASA 1983-2005): promedio anual GHI 4,7-5,1 kWh/m²/día. En el norte del Chaco más cerca de 5,0-5,1. NO usar 5,5.
- **Ley 7599 (dic 2025) y Decreto 6034 (may 2026)**: TRUE. Fuente: BACN, verificado en AGENTS.md.
- **Potencial solar Chaco 1.000-5.000 MW**: PROYECCIÓN (no verificable). Estimación razonable basada en recurso solar disponible, pero no hay estudio oficial que la respalde.
- **99,9% renovable**: PARTIALLY TRUE. AGENTS.md registra 99,998% renovable en 2024. El artículo dice 99,9% — diferencia menor, aceptable.
- **Energía más barata de Sudamérica**: PARTIALLY TRUE. Paraguay tiene tarifas industriales entre las más bajas (USD 0,03-0,05/kWh), pero afirmar "la más barata" sin comparación exhaustiva con todos los países es impreciso. Competidores cercanos: Argentina (subsidiada), Bolivia.

#### Data centers y conectividad
- **Serie GCIE**: creado 2022 (Res. ANDE 46984). Potencia reservada: ~125 MW (2023) → ~822 MW (2025) → 943,8 MW (2026). Es GCIE de criptominería/blockchain; desde 21-oct-2026 la IA/nube/HPC salieron a un grupo propio (Res. 52552/2026). NO decir "0 a 944 MW en tres años" ni "en 2022 no había data centers".
- **HIVE: 300 MW operativos + 100 MW de infraestructura sin asignar en construcción**: TRUE. Fuente: HIVE Q2 FY2027 (9-nov-2026). No llamarlo “expansión GPU”; la capacidad se asignará entre minería, AI y HPC.
- **Yguazú Digital: 3 fases, 10 MW → 100 MW → 1.000 MW**: VERIFICADO (ABC Color, 11-may-2026). El MoU firmado en mayo de 2026 es una declaración de intención no vinculante; las cifras son aspiracionales, no capacidad construida. Fuente: https://www.abc.com.py/economia/2026/05/11/paraguay-y-taiwan-crearan-yguazu-digital-un-gigante-de-ia-que-consumira-una-turbina-y-media-de-itaipu/
- **BID USD 130M para fibra óptica**: TRUE. Fuente: MITIC, BID, verificado en AGENTS.md.
- **20-50 empleos por 100 MW en data centers**: TRUE. Fuente: verificado en AGENTS.md (referencia de industria).
- **Irlanda: ~80 data centers**: UNVERIFIABLE. La cifra exacta varía según fuente: desde 70 hasta 82 según qué se cuenta como "data center". AGENTS.md solo verifica el 23% de consumo. Recomendación: usar "más de 70" o citar fuente (Host in Ireland, CSO Ireland).
- **Loudoun County: 200+ DCs**: TRUE. Fuente: JLARC 2024, verificado en AGENTS.md.

#### Regulación y leyes
- **Anexo C: suspendido abr 2025, reanudado nov 2025**: TRUE. Verificado en AGENTS.md.
- **Acuerdo tarifario vence 31-dic-2026**: TRUE. Verificado en AGENTS.md; sin nuevo acuerdo al 8-dic-2026; reunión de negociación prevista en Brasilia el 16-dic-2026.
- **Ley 7547/2025 reforma Ley de Maquila**: VERIFICADO (27-ago-2026). BACN tiene la norma: "Ley Nº 7547/2025 / DEL RÉGIMEN DE MAQUILA", promulgada y publicada el 08-09-2025. Reemplaza a la Ley 1064/97. URL BACN: https://www.bacn.gov.py/leyes-paraguayas/12853/ley-n-75472025-del-regimen-de-maquila. Confirma tributo único del 1% sobre valor agregado nacional o factura de exportación (el mayor), maquila de servicios, duración máxima de 20 años, devolución de IVA (tope 0,5% para servicios), modalidades shelter/capacidad ociosa. Además existe la Ley 7548/2025 (incentivos fiscales a inversiones) y la Ley 7546/2025 (ensamblaje), según la Cámara de Comercio Paraguay-Brasil.
- **Paraguay sin regulación específica para data centers**: TRUE. Verificado en AGENTS.md ("sin regulación específica. Ley 294/1993 de EIA aplica genéricamente, nunca aplicada al sector").

### Mesa Energética Nacional y gobernanza institucional (verificado ago 2026)

Fuentes: Presidencia.gov.py, MOPC, ABC Color, Última Hora, RDN, RCC, MIC.gov.py, Itaipú.gov.py.

- **Mesa Energética Nacional**: creada por decreto presidencial en 2012 como organismo asesor del Presidente. Fuente: Última Hora (6-ago-2026), Itaipú.gov.py.
- **Reactivación 2023**: el gobierno de Santiago Peña la reactivó en octubre de 2023 con el mandato de actualizar la política energética. Fuente: RDN (9-oct-2023), MOPC Twitter.
- **Política Energética Nacional al 2050**: aprobada por Decreto N.º 2553/24 el 19-20 de septiembre de 2024. Deroga el decreto 6.092/2016. Define 95 objetivos y 385 metas (dato del propio documento, verificado por el fact-checker con fuente del MOPC). Fuente: MOPC (20-sep-2024), Presidencia.gov.py (16 y 29-sep-2024).
  - NOTA: El documento dice "95 objetivos y 385 metas" pero el acceso al PDF completo no está disponible online. Atribuir a "según el MOPC" hasta verificación directa.
- **Meta institucional**: la PEN 2050 incluye la creación y puesta en funcionamiento de un Ministerio de Energía, Hidrocarburos y Minería. Plazo original: 2024. A agosto 2026 no se ha creado (solo existen proyectos de ley). Solo existe el Viceministerio de Minas y Energía (VMME) como dependencia del MOPC. Fuente: MOPC.gov.py.
- **Reconvocatoria 6 agosto 2026**: Peña convocó la Mesa Energética Nacional y dio 30 días para presentar propuestas en 4 ejes: institucionalidad, grandes proyectos de generación, mesa eléctrica público-privada y reglas para inversores. Fuente: ABC Color (8-ago-2026).
- **Proyectos de ley presentados 13 agosto 2026**: el Ejecutivo presentó DOS proyectos de ley en la primera reunión de la Mesa Nacional del Sector Eléctrico presidida por Peña (reunión interinstitucional, reunión "subeléctrica", duró ~2,5 horas). Textos puestos a disposición pública en la web para análisis. Vocero: Guillermo Grance. IMPORTANTE: son proyectos de ley en debate, NO instituciones creadas. Fuente: La Nación (13-ago-2026).
  - NOMBRE OFICIAL (verificado en el texto publicado en energia.paraguay.gov.py, "PRELIMINAR VMME"): "Ministerio de Energía, Minería e Hidrocarburos". La prensa (La Nación) lo llama "Ministerio de Minas y Energía". Recomendación: usar el nombre oficial del proyecto o aclarar la equivalencia.
- **Mesa Energética del MIC+UIP**: dentro del Consejo Asesor Empresarial del MIC, concluyó el 22 de julio de 2026 que "por primera vez en la historia tenemos más proyectos que energía disponible" (Ministro Marco Riquelme). Fuente: RCC (22-jul-2026), MIC.gov.py.
- **Consumo eléctrico**: 29.419 GWh en 2025 (29,4 TWh) según ANDE (14-01-2026): es el CONSUMO NACIONAL (demanda del sistema con pérdidas). El historial ANDE: 18.583 GWh (2021), 19.635 (2022), 22.079 (2023), 26.154 (2024), 29.419 (2025). NO usar ~15-16 TWh como consumo actual (era la cifra ~2019-2020). Excedente exportado ≈35% (~15 TWh).
  - Crecimiento histórico del consumo: ~3-5% CAGR (2019-2025).
  - Crecimiento reciente de demanda (era data centers): a dos dígitos — +12,5% (2025) y +16% acumulado a octubre de 2026 (+17,9% a agosto). Usar "12-21%" es impreciso.
- **6.300 MW (dato viejo)**: coincidía con la potencia disponible de Itaipú para Paraguay (10 turbinas x 700 MW con 10% de margen), no con la demanda de empresas. La fuente nueva (Báez, oct-2026) reporta ~6.000 MW de solicitudes no firmes; usar esa cifra y no presentar 6.300 MW como demanda.

### Proyecto de ley del Ministerio de Energía, Minería e Hidrocarburos (verificado ago 2026)

Fuentes: texto íntegro "PRELIMINAR VMME" (energia.paraguay.gov.py / drive.mitic.gov.py), BACN.

- **El proyecto crea** el "Ministerio de Energía, Minería e Hidrocarburos" con 27 artículos y 3 viceministerios (Energía, Minería, Hidrocarburos). Absorbe al VMME (MOPC) y a la Dirección de Combustibles (MIC). Presentado el 13-ago-2026 en la Mesa Nacional del Sector Eléctrico. Es PROYECTO, no institución creada.
- **Art. 5**: 17 incisos de funciones (a-q). NO decir "una docena" ni un número menor.
- **Art. 10**: coordina 8 entes nominados (Itaipú, Yacyretá, COMIP, ERE, ANDE, PETROPAR, ARRN, INFONA) + cláusula residual (inc. i). La rectoría sectorial (Ley 7278/24, arts. 35-37) alcanza SOLO los incisos d) a i) —incluye al ERE y al catch-all—, NO a las binacionales (a-c) que solo se "coordinan".
- **COMIP no es binacional**: es la "Comisión Mixta Paraguayo-Argentina del Río Paraná" (convenio 1971). Binacionales son solo Itaipú (Brasil) y Yacyretá (Argentina).
- **Art. 18**: 8 fuentes de financiamiento (incisos a-h). NO decir "tres fuentes".
- **Regalías mineras**: 2%-8,4% progresiva sobre renta neta, introducida por Ley 4.935/2013 que modifica la Ley 3.180/2007. NO citar como "Ley 3.180 original".
- **Reparto de regalías mineras**: Ley 4.592/2012 fija 50% gobierno central / 25% departamento / 25% municipio afectado, y su art. 2 obliga a destinar el 100% de esos ingresos exclusivamente a proyectos de infraestructura. (Verificado contra texto íntegro BACN, 19-ago-2026.)
- **Regalías hidrocarburos**: Ley 675/1960, 10% (hasta 5.000 barriles/día), 12% (hasta 10.000), 15% (exceso), sin reparto territorial. NO usar "Ley 779" (no existe).
- **VMME**: denominación legal "Gabinete del Viceministro de Minas y Energía" (Ley 167/1993 creó 2 direcciones; hoy tiene 5). Titular: Mauricio Bejarano.
- **Cita Cáceres (14-ago)**: dijo "respetar sus funciones" (no "blindar" — ese término es del titular de La Nación). "La carta orgánica de la ANDE tiene 62 años" es correcto (Ley 966/1964).
- **Cita Oxilia (15-ago)**: "juez y parte" es cita directa suya. El ente regulador debe ser "técnico e independiente del poder político".
- **UIP/Feprinco**: sin declaración verificada sobre el proyecto. NO atribuirles posición.

### Tarifas ANDE — GCIE y nuevo régimen para IA (verificado 8-dic-2026)

Fuentes: Resolución ANDE 49238/2024, Resolución ANDE P/N° 52552/2026, Pliego de Tarifas Nº 21, ABC Color (23-oct, 24-oct, 1-nov y 4-nov-2026), decretos presidenciales (5306, 5307, 5860, 5861).

- **Tarifa Grupo Consumo Intensivo Especial: 30 US$/MWh**: referencia del GCIE (Res. 49238/2024), vigente para criptominería y blockchain. NO aplicarla a data centers de IA desde el 21-oct-2026.
- **Resolución 52552/2026 (21-oct-2026)**: creó el Grupo de Consumo de Industrias Electrointensivas de Tecnología Avanzada para IA, nube, hiperescala y HPC. Sa sacó del GCIE. Tarifa media: **48,91 US$/MWh en 220 kV** y **56,39 US$/MWh en 23 kV**. Energía: 34,26–45,54 US$/MWh. Potencia reservada: 5,81–12,32 US$/kW-mes en punta y 3,87–8,22 fuera de punta. Exceso: 6× en punta y 4× fuera de punta.
- **Ajuste de la tarifa de IA**: CPI + PPI de EE.UU. (50/50), piso de 2,5% anual, primera actualización en 2028 (rige desde el 1 de julio). Revisión cada dos años por costo medio de generación; revisión integral si sube más de 30% en dos años. Sin tope máximo. La resolución no fija fecha de finalización.
- **Kuntur/Araico**: contrato de 15 años por hasta 286 MW, firmado el 22-oct-2026. Arranca el 1-dic-2026 con 6 MW en 23 kV (56,39 US$/MWh); 146 MW en 220 kV desde abril 2028 y 286 MW desde abril 2029 (48,91 US$/MWh).
- **Decretos de extensión a 15 años (5306, 5307, 5860, 5861, ene-abr 2026)**: TRUE. Extendían la tarifa de 30 a industrias convergentes y data centers. Derogados el 9 de junio de 2026.
- **Renuncia de Félix Sosa (presidente ANDE) el 27 de julio de 2026**: TRUE. Se negó a aplicar los decretos.
- **Nuevo titular Miguel Báez**: recibió la instrucción de definir una tarifa técnica única; la Resolución 52552/2026 es el resultado. No decir que sigue "sin publicar".
- **Demanda de empresas interesadas: 6.000 MW**: cifra reportada por Báez (ABC Color, oct-2026), aclarada como solicitudes no firmes. La ANDE dispone de ~750 MW; con 286 MW de Kuntur quedan ~464 MW. Actualizar el viejo dato de 6.300 MW cuando se cite la fuente nueva.

### Tarifas y finanzas ANDE — estudio Ceare 2026-2030 (verificado 15-ago-2026)

Fuentes: ABC Color / Silvana Bogarín (9-ago-2026), estudio Ceare (UBA, con apoyo del BID, marco ICP/FMI-SRS), CIER 2025.

- **Costo medio de generación ANDE: serie US$24/MWh (2023) → US$26,39 (2025) → ~US$28 tras incrementos de binacionales**: TRUE. Itaipú pasó de 16,75 a 19,28 US$/kW-mes; Yacyretá de 22,60 a 28 US$. NO citar un solo número sin aclarar período.
- **Tarifa media ANDE 2024: US$49,49/MWh**: TRUE. NO confundir con tarifa GCIE (30) ni tarifa técnica (~44). El estudio Ceare parte de 49,2 (Memoria Contable 2024); no son la misma serie.
- **Proyección Ceare 2026-2030**: tarifa media 49,2→68,6 US$/MWh (+39,4%); alta/muy alta tensión 35,3→51,4 (+45,6%); baja tensión 55,8→77,8 (+39,4%). Es proyección/recomendación, NO tarifa aplicada. La tarifa media de IA de 48,91 US$/MWh (220 kV, Res. 52552/2026) ya quedó cerca de la referencia de 51,4 para 2030.
- **Cripto GCIE**: creció el consumo 14,4% (2022-2025) con criptominería vs 6,9% sin ellas. Cargas GCIE: 854 MW (2025) y 803 MW (2026) —demanda efectiva, NO potencia reservada. Los 943,8 MW de AGENTS.md son potencia reservada/contratada del GCIE cripto/blockchain; la IA/nube/HPC ya no se incluyen desde el 21-oct-2026. Distinguir siempre.
- **Pérdidas de distribución ANDE**: 23,4% (2023) → 21,9% (2024) → 20,03% (2025). Comparables: Celesc 8,9%, Cemig 14,7%, EPEC 13%.
- **Morosidad particulares (sin Estado)**: 14,02% (2018) → 28,95% pico (2023) → 22,04% (2024) → 18,79% (2025).
- **Finanzas ANDE**: insuficiencia de rentabilidad US$468,2M (2002) → US$1.800M (2025) / US$2.000M (2026); deuda LP US$343,46M (2010) → US$1.664,29M (2026e); inversión récord 2025 US$349,2M. Carta Orgánica (Ley 966/1964, arts. 85 y 88) exige rentabilidad 8-10% sobre inversión inmovilizada.
- **CIER 2025**: tarifa residencial PY US$46/MWh e industrial US$35/MWh — las más bajas de 13 países (residencial media regional; industrial menor a El Salvador 207 y Colombia 181). Respaldan "la más barata de Sudamérica" con fuente citable.
- **Acuerdo Operativo Itaipú 2007**: expira 31-dic-2026 (renovado 2024-2026 por entendimiento del 16-abr/9-may-2024). Beneficio ~US$200M/año; desde 2027 la ANDE contratará toda su necesidad de potencia y podrá vender sobrante en Brasil (aún no vendió 1 kWh). NO confundir con Anexo C (reanudado nov-2025) ni con acuerdo tarifario (19,28, vence 31-dic-2026).
- **Plan Maestro ANDE 2024-2043**: ~800 MW/año promedio de generación fotovoltaica. Primera licitación: planta solar Loma Plata (Chaco), anunciada mayo-2026. AGO-2026: ninguna planta utility-scale en operación — usar "la primera licitación se anunció en mayo de 2026", NO "no hay ningún proyecto".

**Recordatorio de mantenimiento:** re-verificar la tarifa de ANDE cada 30 días. Última verificación: 8-dic-2026 (Res. 52552/2026 vigente; GCIE 30 sigue para criptominería). Próxima: 7-ene-2027. Si cambia, actualizar `_data/energia.yml`, `_includes/calculadora-energetica.html` y `calculadora-energetica.markdown` en menos de 48h.

### Tarifas eléctricas internacionales para data centers (verificado ago 2026)

Fuentes: Eurostat (nrg_pc_205, abril 2026), fuentes de mercado (CBRE, JLL, DCP reports), AGENTS.md.

- **Irlanda (Dublín) 150–190 USD/MWh (rango PPA data center)**: TRUE. Rango de mercado para PPAs de gran escala. Eurostat confirma €255/MWh (~276 USD/MWh) para consumidores no-domésticos medianos (500–2.000 MWh/año) en S2 2025 — los data centers negocian por debajo de ese techo. Fuentes: Eurostat + fuente de mercado independiente.
- **Suecia (Luleå) 45–65 USD/MWh**: TRUE. Dos fuentes de mercado independientes coinciden.
- **Chile 85–100 USD/MWh**: TRUE. Una fuente de mercado.
- **Virginia, EE.UU. 95–130 USD/MWh**: TRUE. Una fuente de mercado (Dominion Energy, PJM).
- **Paraguay 30–45 USD/MWh**: Rango con fuente primaria verificada (ANDE, Res. 49238/2024) pero en revisión activa. Ver sección Tarifas ANDE arriba.

### Pagos digitales — QR Hub y QR interoperable (verificado oct-2026)

Fuentes: BCP, La Nación (31-ago, 8-sep y 30-jul-2026), ABC Color (19-may y 6-ago-2026), Bancard, BACN, INE. Páginas BCP devuelven 403 anti-bot: citar la URL y contrastar con prensa/Guía PY-QR.

- **QR Hub/QR Sip**: plataforma centralizada del BCP dentro del SPI. Pago por transferencia directa entre cuentas, no tarjeta. Tope **1,5% IVA incluido**; límite **G. 10 millones**; solo guaraníes. No es billetera ni conexión con Pix.
- **Bancard/PY-QR**: red privada bajo estándar PY-QR. **181.000 comercios**, **75+ aplicaciones** (bancos, financieras, cooperativas y billeteras), **68,1%** de los pagos electrónicos de esa red, **20,2M** operaciones en abril-2026 (+61% interanual), **3,7M** usuarios y **8/10** compras de e-commerce con QR. Son datos de la red de Bancard, no totales nacionales.
- **700.000 códigos** (BCP, 8-sep-2026) son códigos generados, **no comercios**: pueden incluir códigos personales y el BCP no difundió el desglose.
- **Brecha**: ~**100.000** comercios adheridos a alguna red de pagos vs. más de **950.000** mipymes (DNIT). Las cifras 100.000/181.000 **no cierran entre sí**: no presentarlas como universos separados; reconocer que miden cortes o definiciones distintas.
- **PISP**: 2 autorizadas y 4 en evaluación (jun-2026).
- **SPI**: 382M operaciones en 2025 y 2,5M transferencias/día (BCP). No confundir SIP (marca del sistema) con SPI (módulo instantáneo).
- **Tarjetas**: topes 3% crédito / 2% débito desde 1-jul-2026. Transferencias simples persona-persona gratuitas (Ley 7503/2025).
- **QR estático gratuito**: obligación de la Guía PY-QR (Circular SGGOF 008/2024) al PSP, no del reglamento en abstracto.
- **NFC**: incorporado a la normativa, proyección para la primera parte de 2027; **no operativo**.
- **Cronología**: Res. 12/2024 (24-jul-2024, plazo 30-jun-2025) → Ley 7503/2025 (27-jun-2025) → Res. 24/2025 interoperabilidad (11-dic-2025) → Res. 2 Acta 12 (12-mar-2026, G.10M, QR Hub y NFC) → producción 29-jun-2026 → 700.000 códigos (8-sep-2026).

### Ueno y datos personales (verificado nov-2026)

Fuentes: TEDIC (12-nov-2026), ABC Color (3 y 7-nov-2026), Última Hora (10 y 11-nov-2026), El Observador (9-nov-2026), BACN (Leyes 2334/2003, 861/1996, 7593/2025, 6534/2020).

- **Resolución:** el BCP dispuso la resolución de ueno bank el **2-nov-2026** por insuficiencia de solvencia por debajo del **50%** del mínimo. La app, las tarjetas, los cajeros y las sucursales se suspendieron el **3-nov-2026**.
- **FGD:** garantiza hasta **75 salarios mínimos** por depositante y por entidad (G. 228.300.000). El anticipo pagado fue de hasta **40 salarios mínimos**: **1.812.348 personas** y **USD 644 M**.
- **Clientes:** el banco declaraba **2.941.996 clientes/cuentas** a jun-2026; el BCP identificó **~1,8 millones de depositantes**. No son personas únicas y no consta que todas hayan entregado biometría.
- **No clientes:** Expo 2025 con app Tuti, pago con Ueno y verificación biométrica de ITTI (mismo grupo); convenio IPS–Ueno de abril 2025 para Fe de Vida de quienes cobran por el banco; reconocimiento facial en estadios de la APF; apps UNID.
- **Cita Schreiner (9-nov-2026):** “Su negocio no es bancario, es capturar los datos biométricos de millones de personas…”. Es una **acusación política**, no una sentencia.
- **Datos:** no hay información pública sobre venta, transferencia o destino de las bases; tampoco evidencia de uso gubernamental de la base de Ueno. No afirmar ninguna de las dos cosas.
- **Leyes:** la Ley 2334/2003 no menciona datos personales; la Ley 861/1996 mantiene el secreto bancario (excepción estrecha de “sumas recibidas” para liquidación); la Ley 7593/2025 rige desde el **27-nov-2027**; la Ley 6534/2020 cubre solo datos crediticios. No hay autoridad general de datos operativa.
- **No usar** “datos públicos” para la base de Ueno: son datos personales en manos privadas.

### IA, soledad y dependencia (verificado oct-2026)

Fuentes: Science (26-mar-2026), OII (jul-2026), Common Sense (jul-2025), RAND (3-jun-2026), JCR (2025), Fang et al. (2025), TBIJ (7-jun-2026), Autor et al. (NBER 2026), Stanford Digital Economy Lab (12-ago-2026), ILO (2025), STEPS 2022 vía Psychiatry International (2026), WHO Mental Health Atlas 2024, Altman/BlackRock (11-mar-2026).

- **Sycophancy:** 11 modelos afirmaron las acciones del usuario **49% más** que humanos; N=2.405; una interacción reduce la disposición a reparar conflictos. Science 2026.
- **Uso emocional:** OII, 2.000 adultos UK: **31%** de usuarios regulares usa LLMs para apoyo personal/emocional; **38%** del total confía para consejos de pareja.
- **Compañía IA:** 220M descargas y USD 82M en 1S-2025 (Appfigures, estimación); 72% de teens de EE.UU. probó una app, 52% la usa regularmente (Common Sense); 19,2% de jóvenes 12-21 usó chatbots para salud mental y 63,3% no lo dijo a nadie (RAND).
- **Soledad:** JCR encontró alivio **momentáneo** comparable a hablar con otra persona; Fang et al. (n=981) halló que el uso voluntario intensivo se **asocia** a más soledad y dependencia, no causalidad. No hay encuesta nacional paraguaya de soledad.
- **Diseño:** 37,4% de respuestas de despedida en seis apps usaron manipulación emocional; engagement posterior hasta 14× (TBIJ).
- **Trabajo:** Autor et al. (133 abogados): IA mejora calidad, pero junior no retienen la mejora sin IA; Stanford: empleo 22-25 en ocupaciones expuestas **19%** por debajo del contrafactual; ILO: 1 de cada 4 empleos con exposición, 3,3% alta. “Brain fry”: 14% de quienes usan IA en encuesta de 1.488 trabajadores de EE.UU.
- **Paraguay:** STEPS 2022: 35,8% síntomas de depresión, 22,4% pánico, 8,0% ideación suicida (tamizajes, no diagnósticos); 1,2 psiquiatras/100.000 (Atlas 2024; rango 1,2-1,9 con SIMH 2020); 1,5% del gasto público en salud; sin encuesta nacional de salud mental en 10 años. 73% declara usar IA (WIN/ICA vía Última Hora, feb-2026; submuestra no publicada).
- **Altman (BlackRock, 11-mar-2026):** “Fundamentally our business... is going to look like selling tokens”; “intelligence is a utility like electricity or water and people buy it from us on a meter”. **No** está verificada “people will pay for intelligence”.
- **Legal:** Ley 7593/2025 rige desde 27-nov-2027; no hay ley de IA vigente, hay dos proyectos en trámite; no se identificó norma sobre antropomorfismo, dependencia, crisis o menores.

#### Graduados STEM
- **~400 graduados en informática por año**: TRUE (INE vía La Tribuna, 22-01-2026). NO usar "400-600" ni "600" como techo. Estimación sectorial: 20-50 empleos por 100 MW en data centers.

### Auditoría de sitio — estado 25-nov-2026

- **Squirrel:** 85/100 (B), 0 errores. Performance 94, Accessibility 99, Core SEO 100, Structured Data 100.
- **Lighthouse mobile:** Performance 89-99 en las mediciones previas (variación atribuida a GTM/GA); Accessibility **100**; Best Practices **100**; LCP 1,2 s; CLS 0; TBT 440 ms atribuido a `gtag/js` (GTM/GA), no al sitio. AdSense se retiró por completo el 5-dic-2026.
- **PSI:** Performance reportado 99. El único render-blocking es `styles.css` (8,1 KiB, ~120 ms); no se fuerza CSS async para evitar FOUC/CLS.
- **Seguridad:** persisten warnings de headers HTTP (HSTS/CSP/XFO) porque GitHub Pages no permite headers personalizados. `X-Frame-Options` ya **no** se declara por `<meta>`, que era inválido y generaba error de consola.
- **Contraste:** badges y tags corregidos; enlaces en prosa y cookie banner subrayados.
- **Cierre (actualizado 5-dic-2026):** 64 análisis completos, 0 parciales, 0 legacy.

**Pendiente:** mejorar headers reales solo si se migra a Cloudflare/Netlify; no introducir CSS async por 120 ms.
