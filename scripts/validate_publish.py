#!/usr/bin/env python3
"""
validate_publish.py - Pre-commit hook para validar articulos antes de publicar.

Modo pre-commit (sin args): detecta cambios en _posts/ y valida.
Modo manual: python scripts/validate_publish.py --check _posts/2026-07-10-slug.md
"""

import os
import re
import sys
import glob
import urllib.request
import urllib.error
from urllib.parse import urlparse
import subprocess

import yaml

from check_observatorio import check_post as check_observatorio_post
from site_counts import NON_ANALYSIS
from url_policy import is_allowed_403, is_allowed_homepage, load_allowlist, load_homepage_allowlist

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(REPO_DIR, "_posts")
EXIT_PASS = 0
EXIT_FAIL = 1

CLICKBAIT = [
    "increible", "nadie te dice", "la verdad sobre",
    "todos deberian", "nunca imaginaste", "cambiarlo todo",
    "lo que nadie", "te sorprendera",
]

ALTERNATIVAS_COLON = (
    "Usar estructura sin dos puntos. Alternativas:\n"
    "  - Verbo conjugado: 'Paraguay aprobo una ley que cambia las reglas'\n"
    "  - Conector causal: 'Por que Paraguay es el ultimo pais que apuesta por Taiwan'\n"
    "  - Preposicion: 'Sin red de 500 kV no hay IA en Paraguay'\n"
    "  - Sujeto + predicado lineal: 'Paraguay tiene energia pero no la red para transportarla'"
)


def get_staged_posts() -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True, cwd=REPO_DIR
    )
    if result.returncode != 0:
        return []
    files = [f for f in result.stdout.strip().split("\n") if f.startswith("_posts/") and f.endswith(".md")]
    return files


def get_new_posts() -> list[str]:
    """Posts NUEVOS (--diff-filter=A). Solo estos disparan el gate del observatorio;
    los posts modificados se validan por-post pero no exigen tocar todo el observatorio."""
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=A"],
        capture_output=True, text=True, cwd=REPO_DIR
    )
    if result.returncode != 0:
        return []
    return [f for f in result.stdout.strip().split("\n") if f.startswith("_posts/") and f.endswith(".md")]


def get_last_n_posts(n: int = 3) -> list[dict]:
    posts = sorted(glob.glob(os.path.join(POSTS_DIR, "*.md")), reverse=True)
    result = []
    for p in posts:
        content = read_file(p)
        title = extract_frontmatter_field(content, "title")
        categories = extract_frontmatter_field(content, "categories", "").strip()
        if categories == "articulos" and title:
            result.append({"file": os.path.basename(p), "title": title})
            if len(result) >= n:
                break
    return result


def read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def extract_frontmatter_field(content: str, field: str, default: str = "") -> str:
    match = re.search(rf"^{field}:\s*\"?(.*?)\"?\s*$", content, re.MULTILINE)
    if match:
        value = match.group(1).strip().rstrip('"')
        if field == "categories":
            # El mismo valor se escribe como `articulos` o como `[articulos]`
            # en el front matter. Sin normalizar, los 14 posts en forma de
            # lista quedaban fuera de TODOS los checkeos de ecosistema.
            value = value.strip().strip("[]").strip().strip("'\"")
        return value
    return default


def extract_body(content: str) -> str:
    match = re.split(r"^---\s*$", content, maxsplit=2, flags=re.MULTILINE)
    if len(match) >= 3:
        return match[2].strip()
    return ""


def check_title(title: str, ultimos_3: list[dict]) -> tuple[list[str], list[str]]:
    errors = []
    warnings = []

    if len(title) > 70:
        errors.append(f"Titulo excede 70 caracteres ({len(title)} chars)")

    if "!" in title:
        errors.append("Titulo contiene signo de exclamacion")

    if ":" in title:
        errors.append(f"Titulo usa formula '[X]: [Y]'. {ALTERNATIVAS_COLON}")

    if "?" in title:
        preguntas = sum(1 for p in ultimos_3 if "?" in p["title"])
        if preguntas >= 1:
            errors.append(
                "Titulo usa pregunta, pero ya hay preguntas en los ultimos 3 articulos. "
                "Usar afirmacion. Maximo 1 de cada 5 articulos puede ser pregunta."
            )

    for palabra in CLICKBAIT:
        if palabra in title.lower():
            errors.append(f"Patron de clickbait detectado: '{palabra}'")

    titulos_prev = [p["title"] for p in ultimos_3 if p["title"] != title]
    for prev in titulos_prev:
        if title[:30].lower() == prev[:30].lower():
            warnings.append(
                f"Los primeros 30 caracteres del titulo coinciden con '{prev[:50]}...'. "
                "Variar la apertura."
            )

    return errors, warnings


def count_contextual_internal_links(body: str) -> list[str]:
    """Enlaces internos del cuerpo, sin contar la pilar obligatoria.

    Acepta Liquid `{% post_url ... %}` y rutas hardcodeadas `](/ruta/)`.
    Devuelve una lista sin duplicados para poder mostrar la evidencia.
    """
    links = re.findall(r'\{%\s*post_url\s+[^%]+\%\}', body)
    links += re.findall(r'\]\((/[^\)]+)\)', body)
    return sorted({
        link for link in links
        if not link.startswith("/ia-en-paraguay")
    })


def _congelados_por_cierre(base: str) -> set[str]:
    """Posts con cierre parcial/legacy: el gate de proceso los mantiene congelados."""
    manifest = os.path.join(base, "_data", "cierres.yml")
    if not os.path.exists(manifest):
        return set()
    with open(manifest, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return {
        entry.get("slug") for entry in data.get("cierres", [])
        if entry.get("estado") != "completo"
    }


def load_internal_link_exceptions(base: str) -> tuple[dict[str, dict], list[str]]:
    """Excepciones documentadas: requieren `motivo` y `tarea` verificables.

    Una excepción sin esos campos no se aplica: nadie puede abrir un hueco
    silencioso en el gate con una entrada a medias.
    """
    path = os.path.join(base, "_data", "enlaces_internos_excepciones.yml")
    if not os.path.exists(path):
        return {}, []
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    valid: dict[str, dict] = {}
    invalid: list[str] = []
    for entry in data.get("excepciones", []) or []:
        slug = entry.get("slug") if isinstance(entry, dict) else None
        if not isinstance(slug, str) or not slug.strip():
            invalid.append("(sin slug)")
            continue
        if not str(entry.get("motivo", "")).strip() or not str(entry.get("tarea", "")).strip():
            invalid.append(slug)
            continue
        valid[slug] = entry
    return valid, invalid


def _link_count_for_slug(base: str, slug: str) -> int | None:
    path = os.path.join(base, "_posts", f"{slug}.md")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    if "articulos" not in extract_frontmatter_field(content, "categories", ""):
        return None
    return len(count_contextual_internal_links(extract_body(content)))


def find_posts_with_few_internal_links(repo_dir: str | None = None) -> list[tuple[str, int]]:
    """Articulos publicados con menos de 2 enlaces internos contextuales.

    Reutiliza el gate de `check_post` pero sobre todo `_posts/`, no solo sobre
    los posts nuevos o modificados: la deuda anterior al gate quedaba invisible.
    Los posts con cierre parcial/legacy están congelados por el gate de proceso;
    se revisan cuando el manifiesto los registre como completos. Los ensayos y
    la bienvenida (`NON_ANALYSIS`) no son análisis y no entran en este universo.
    Las excepciones solo valen si están documentadas con motivo y tarea.
    """
    base = repo_dir or REPO_DIR
    congelados = _congelados_por_cierre(base)
    excepciones, _ = load_internal_link_exceptions(base)
    deficient = []
    for path in sorted(glob.glob(os.path.join(base, "_posts", "*.md"))):
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        slug = os.path.basename(path)[:-3]
        if "articulos" not in extract_frontmatter_field(content, "categories", ""):
            continue
        if slug in congelados or slug in NON_ANALYSIS or slug in excepciones:
            continue
        count = len(count_contextual_internal_links(extract_body(content)))
        if count < 2:
            deficient.append((slug, count))
    return deficient


def find_stale_internal_link_exceptions(repo_dir: str | None = None) -> list[str]:
    """Excepciones que ya no corresponden: se eliminan del YAML."""
    base = repo_dir or REPO_DIR
    excepciones, _ = load_internal_link_exceptions(base)
    congelados = _congelados_por_cierre(base)
    stale = []
    for slug in sorted(excepciones):
        if slug in congelados:
            continue
        count = _link_count_for_slug(base, slug)
        if count is None or count >= 2:
            stale.append(slug)
    return stale


def _research_dir_for(post_path: str, topic: str) -> str:
    """Resuelve la carpeta de investigación desde el manifiesto de cierre."""
    manifest_path = os.path.join(REPO_DIR, "_data", "cierres.yml")
    slug = os.path.basename(post_path)[:-3]
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            entries = (yaml.safe_load(f) or {}).get("cierres", [])
        entry = next((e for e in entries if e.get("slug") == slug), None)
        if entry and entry.get("research_dir"):
            return os.path.join(REPO_DIR, entry["research_dir"])
    except (OSError, yaml.YAMLError):
        pass
    return os.path.join(REPO_DIR, "research_" + topic)


def check_cierre(post_path: str) -> list[str]:
    """Gate de cierre: todo articulo de analisis exige su carpeta de investigacion
    con plan, findings, gap report y spot-check del editor. Los pasos de verificacion
    se demuestran con artefactos; no dependen de la disciplina de nadie."""
    base = os.path.basename(post_path)
    m = re.match(r"\d{4}-\d{2}-\d{2}-(.+)\.md", base)
    if not m:
        return []
    topic = m.group(1)
    research_dir = _research_dir_for(post_path, topic)
    rel = os.path.relpath(research_dir, REPO_DIR).replace("\\", "/")
    if not os.path.isdir(research_dir):
        return [f"Cierre: falta '{rel}/' (plan, findings, gap report, spot-check)"]
    errors = []
    for fname in ("research_plan.md", "gap_report.md", "spotcheck.md"):
        if not os.path.exists(os.path.join(research_dir, fname)):
            errors.append(f"Cierre: falta el artefacto obligatorio '{rel}/{fname}'")
    if not glob.glob(os.path.join(research_dir, "findings_*.md")):
        errors.append(f"Cierre: faltan '{rel}/findings_*.md'")
    return errors


def check_post(post_path: str, ultimos_3: list[dict], require_cierre: bool = True, check_urls: bool = True) -> tuple[list[str], list[str]]:
    errors = []
    warnings = []
    content = read_file(post_path)

    if not content:
        return ["No se pudo leer el archivo"], []

    title = extract_frontmatter_field(content, "title")
    seo_title = extract_frontmatter_field(content, "seo_title")
    description = extract_frontmatter_field(content, "description")
    categories = extract_frontmatter_field(content, "categories", "")
    body = extract_body(content)

    if not title:
        errors.append("No se encontro titulo en el frontmatter")
        return errors, warnings

    e, w = check_title(title, ultimos_3)
    errors.extend(e)
    warnings.extend(w)

    if seo_title:
        if not 13 <= len(seo_title) <= 43:
            errors.append(f"seo_title debe tener 13-43 chars (tiene {len(seo_title)})")
        if "!" in seo_title:
            errors.append("seo_title contiene signo de exclamacion")
    elif len(title) + len(" | muchotexto.net") > 60:
        warnings.append(
            "Titulo renderizado >60 chars: agregar seo_title (13-43) sin truncar el H1"
        )

    if not categories:
        errors.append("Categoria no definida en frontmatter")

    # Los ensayos y la bienvenida son `articulos`, pero no son análisis:
    # el universo canónico `NON_ANALYSIS` de site_counts excluye la plantilla
    # de análisis (cierre, TL;DR, Fuentes, extensión, enlaces internos, pilar).
    # Los chequeos generales (título, meta, URLs, acentos) siguen vigentes.
    es_analisis = (
        "articulos" in categories
        and os.path.basename(post_path)[:-3] not in NON_ANALYSIS
    )

    if es_analisis and require_cierre:
        errors.extend(check_cierre(post_path))
        errors.extend(check_observatorio_post(post_path))

    if es_analisis:
        tldr = re.search(r'^>\s*\*\*En resumen:\*\*', body, re.MULTILINE)
        if not tldr:
            errors.append(
                "Falta el bloque TL;DR obligatorio: '> **En resumen:**' con 3-4 bullets "
                "despues del hook y antes del primer H2."
            )
        else:
            first_h2 = re.search(r'^##\s', body, re.MULTILINE)
            if first_h2 and tldr.start() > first_h2.start():
                errors.append("El bloque 'En resumen' debe ir antes del primer H2.")
            block = body[tldr.start():].split("\n\n", 1)[0]
            bullets = re.findall(r'^>\s*-\s+\S', block, re.MULTILINE)
            if len(bullets) < 3:
                errors.append(
                    f"El bloque 'En resumen' necesita 3-4 bullets (tiene {len(bullets)})."
                )

        pilar = extract_frontmatter_field(content, "pilar")
        resumen = extract_frontmatter_field(content, "resumen")
        tags = extract_frontmatter_field(content, "tags")
        if not re.fullmatch(r"[1-5]", pilar or ""):
            errors.append("pilar obligatorio y debe ser 1-5 en el frontmatter")
        if not resumen:
            errors.append("resumen obligatorio en el frontmatter (blurb factual de la pilar)")
        if not tags:
            errors.append("tags obligatorio en el frontmatter")
        if not description:
            errors.append("description obligatoria en el frontmatter (meta SEO)")

        clean_body = re.sub(r"<script\b.*?</script>", "", body, flags=re.DOTALL | re.IGNORECASE)
        word_count = len(re.findall(r"\b\w+\b", clean_body))
        if word_count < 1500:
            errors.append(f"Articulo long-form demasiado corto: {word_count} palabras (minimo 1.500)")
        elif word_count > 3000:
            warnings.append(f"Articulo long-form largo: {word_count} palabras (maximo recomendado 3.000)")

        h2_sections = re.findall(r"^##\s+(.+)$", body, re.MULTILINE)
        h2_body = [h for h in h2_sections if h.strip().lower() != "fuentes"]
        if not 4 <= len(h2_body) <= 7:
            warnings.append(f"Secciones H2 fuera del rango 4-7: {len(h2_body)}")

        fuentes_match = re.search(r"(?m)^##\s+Fuentes\s*$|\*\*Fuentes:\*\*", body)
        if not fuentes_match:
            errors.append("Falta la seccion de Fuentes ('## Fuentes' o '**Fuentes:**')")
        else:
            sources_block = body[fuentes_match.end():]
            source_urls = {u for u in re.findall(r"https?://[^\s\)]+", sources_block)}
            if len(source_urls) < 5:
                errors.append(f"Fuentes externas insuficientes: {len(source_urls)} (minimo 5)")

        if '"@type": "FAQPage"' not in content and '"@type":"FAQPage"' not in content:
            errors.append("FAQ schema requerido: agregar FAQPage con 3 preguntas")

        if "/ia-en-paraguay/" not in content:
            errors.append("Falta enlace a pagina pilar /ia-en-paraguay/ en el cuerpo del articulo")

    # === INTERNAL LINKS ===
    # La pilar tiene su propio gate (INV-19). Este cuenta enlaces contextuales
    # verificables: 2 mínimo para articulos, según estrategia §5.
    internal_links = count_contextual_internal_links(body)
    if es_analisis and len(internal_links) < 2:
        errors.append(
            f"Enlaces internos contextuales insuficientes: {len(internal_links)} "
            f"(mínimo 2 además de la pilar). Agregar enlaces con hechos verificables."
        )
    elif len(internal_links) < 2:
        warnings.append(
            f"Pocos links internos: {len(internal_links)} (mínimo 2 recomendados)"
        )

    # === URL HEALTH CHECK (solo en modo --check) ===
    urls = re.findall(r'\((https?://[^\)]+)\)', body)
    external_urls = [u for u in urls if 'muchotexto.net' not in u]
    if check_urls and external_urls:
        try:
            import urllib.request
            import ssl
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            broken_404 = []
            broken_403 = []
            broken_other = []
            allow403 = load_allowlist()
            for url in external_urls:  # todas: un 404 en la fuente 11 también bloquea
                try:
                    req = urllib.request.Request(url, headers={'User-Agent': 'muchotexto-validator/1.0'})
                    resp = urllib.request.urlopen(req, timeout=5, context=ctx)
                    if resp.status != 200:
                        broken_other.append((url, resp.status))
                except urllib.error.HTTPError as e:
                    # 403 anti-bot: solo se acepta si el dominio está en la allowlist.
                    if e.code == 403 and is_allowed_403(url, allow403):
                        continue
                    if e.code in (404, 410):
                        broken_404.append(url)
                    elif e.code == 403:
                        broken_403.append(url)
                    else:
                        broken_other.append((url, e.code))
                except Exception:
                    broken_other.append((url, "sin respuesta"))
            if broken_404:
                errors.append("URLs 404/410 (bloqueante): " + ", ".join(broken_404[:6]))
            if broken_403:
                warnings.append("URLs 403 fuera de allowlist (revisar): " + ", ".join(broken_403[:6]))
            if broken_other:
                warnings.append(f"URLs no verificables ({len(broken_other)}): " + ", ".join(u for u, _ in broken_other[:6]))
        except:
            pass  # si falla el import, no bloquea

    # === FUENTES: detectar URLs que apuntan a homepage (regla §5.1) ===
    # §5.1 exige el formato [Medio — "Título del artículo"](URL específica) (fecha).
    # Una URL cuyo path está vacío o es "/" apunta a la portada, no al artículo
    # concreto. (Error histórico: el #55 citaba abc.com.py/, lanacion.com.py/,
    # etc. en vez de la URL de la noticia específica.)
    homepage_urls = []
    for url in external_urls:
        try:
            path = urlparse(url).path.rstrip("/")
            if not path:
                homepage_urls.append(url)
        except Exception:
            pass
    allow_home = load_homepage_allowlist()
    bad_home = [u for u in homepage_urls if not is_allowed_homepage(u, allow_home)]
    if bad_home:
        errors.append(
            "Fuentes con URL de homepage (bloqueante): "
            + ", ".join(bad_home[:6])
            + ". Usar la URL específica o agregar el dominio a scripts/url_homepage_allowlist.txt si la portada ES la fuente primaria."
        )

    if not description:
        warnings.append("Meta description no definida en frontmatter")
    elif len(description) > 155:
        warnings.append(f"Meta description muy larga: {len(description)} chars (max 155)")

    # === ACENTOS: patrones criticos (ERROR) + diccionario (WARNING) ===
    missing_accents = []
    # Critical patterns that keep recurring in our content
    checks = [
        (r'\bmas\b', 'más'), (r'\besta\b', 'está'), (r'\bte\b', 'té'),
        (r'\bano\b', 'año'), (r'\bpais\b', 'país'),
        (r'\bperdio\b', 'perdió'), (r'\bprohibio\b', 'prohibió'),
        (r'\bratifico\b', 'ratificó'), (r'\bparalizo\b', 'paralizó'),
        (r'\bpodria\b', 'podría'), (r'\bseria\b', 'sería'), (r'\btenia\b', 'tenía'),
        (r'\bpublico\b', 'público'), (r'\bpublica\b', 'pública'), (r'\bpublicas\b', 'públicas'),
        (r'\barticulo\b', 'artículo'), (r'\btitulo\b', 'título'),
        (r'\bningun\b', 'ningún'), (r'\bsegun\b', 'según'), (r'\bdespues\b', 'después'),
        (r'\bcampanas\b', 'campañas'), (r'\benganos\b', 'engaños'),
        (r'\bregion\b', 'región'), (r'\bregulacion\b', 'regulación'),
        (r'\btecnologia\b', 'tecnología'), (r'\benergia\b', 'energía'),
        (r'\beconomia\b', 'economía'), (r'\beducacion\b', 'educación'),
        (r'\btransmision\b', 'transmisión'), (r'\binformacion\b', 'información'),
        (r'\binvestigacion\b', 'investigación'),
    ]
    text_to_check = f"{title or ''} {description or ''}"
    for pattern, correct in checks:
        match = re.search(pattern, text_to_check, re.IGNORECASE)
        if match:
            found = match.group(0)
            missing_accents.append(f"'{found}' deberia ser '{correct}'")
    if missing_accents:
        errors.append("ACENTOS FALTANTES en titulo o description: " + ", ".join(missing_accents))

    # Dictionary-based spellcheck (warning only, catches unexpected patterns)
    try:
        dict_path = os.path.join(os.path.dirname(__file__), 'es_ES.dic')
        if os.path.exists(dict_path):
            with open(dict_path, 'r', encoding='utf-8') as f:
                spanish_words = set(line.strip().split('/')[0] for line in f if line.strip() and not line.startswith('#'))
            words_in_text = set(re.findall(r'\b[a-záéíóúñü]+\b', text_to_check, re.IGNORECASE))
            unknown = [w for w in words_in_text if w.lower() not in spanish_words and w.islower()]
            if unknown:
                warnings.append(f"Posibles errores ortograficos (dict): {', '.join(sorted(unknown)[:8])}")
    except:
        pass

    # === CHECK: texto 100% ASCII (sin acentos) ===
    non_ascii = any(ord(c) > 127 for c in (title or '') + (description or ''))
    if not non_ascii and (title or description):
        warnings.append(
            "El titulo y description no contienen ningun caracter acentuado. "
            "El espanol tiene acentos (a, e, i, o, u, n). Revisar."
        )

    # === CHECK: superlativos regionales/mundiales (warning) ===
    # Regla AGENTS.md: un superlativo ("el mas barato de la region", "el unico
    # del mundo") exige verificar el UNIVERSO COMPLETO, no la muestra citada.
    # Este check no decide verdad: obliga a declarar la fuente en la linea.
    super_patterns = [
        r'\b(el|la|los|las)\s+m[aá]s\s+(barat\w+|car[oa]s?|grande\w*|r[aá]pid\w+|alt[oa]s?|baj[oa]s?|limpia\w*|ambicios\w+|competitiv\w+)\s+(de|del|en)\s+(la\s+regi[oó]n|sudam[eé]rica|latinoam[eé]rica|am[eé]rica\s+latina|el\s+mundo|el\s+pa[ií]s|la\s+historia)\b',
        r'\b(el|la)\s+[uú]nic[oa]\s+\w+\s+(de|del|en)\s+(la\s+regi[oó]n|sudam[eé]rica|latinoam[eé]rica|am[eé]rica\s+latina|el\s+mundo)\b',
        r'\b(ning[uú]n\s+otr[oa]\s+pa[ií]s|el\s+primero\s+(del|en\s+el)\s+mundo)\b',
    ]
    super_found = []
    for para in body.splitlines():
        for pat in super_patterns:
            if re.search(pat, para, re.IGNORECASE):
                frag = para.strip()[:90]
                super_found.append(frag)
                break
    if super_found:
        warnings.append(
            "Superlativo regional/mundial detectado (verificar contra el UNIVERSO "
            "COMPLETO, no la muestra citada — regla §5.7): " + " | ".join(super_found[:3])
        )

    slug = os.path.basename(post_path)
    slug_no_ext = slug.replace(".md", "")
    if not slug_no_ext.isascii():
        warnings.append(f"Slug contiene caracteres no-ASCII: {slug}")

    return errors, warnings


def check_proximamente(new_posts: list[str]) -> list[str]:
    """Un articulo publicado no puede seguir figurando en 'Próximamente'.

    Se usa tanto desde el hook (posts nuevos) como desde `--check`, para que
    verificar un post suelto corra exactamente el mismo gate.
    """
    errors = []
    pillar_path = os.path.join(REPO_DIR, "ia-en-paraguay.markdown")
    pillar_content = read_file(pillar_path)

    for post_file in new_posts:
        content = read_file(os.path.join(REPO_DIR, post_file))
        title = extract_frontmatter_field(content, "title")
        categories = extract_frontmatter_field(content, "categories", "").strip()
        if "articulos" not in categories or not title:
            continue

        scope = pillar_content
        pilar = extract_frontmatter_field(content, "pilar", "").strip()
        if pilar:
            # Solo comparar contra el "Proximamente" del pilar del articulo.
            # El chequeo global marcaba falsos positivos con palabras genericas
            # como "Paraguay" que aparecen en otros pilares.
            section = re.search(
                rf'<!-- PILAR:{re.escape(pilar)}:INICIO -->(.*?)(?=\n## |\Z)',
                pillar_content,
                re.DOTALL,
            )
            if section:
                scope = section.group(1)

        pm_sections = re.findall(
            r'\*\*Pr.{1,2}ximamente:\*\*\s*(.+?)(?:\n\n|\n\*|\Z)', scope, re.DOTALL
        )
        if not pm_sections:
            continue

        title_words = set(re.findall(r'\w+', title.lower()))
        stopwords = {'para', 'como', 'esta', 'entre', 'sobre', 'desde',
                     'ante', 'hacia', 'tiene', 'cada', 'vez', 'mucho'}
        keywords = {w for w in title_words if len(w) >= 4 and w not in stopwords}
        for pm_text in pm_sections:
            pm_lower = pm_text.lower()
            matched = next((kw for kw in sorted(keywords) if kw in pm_lower), None)
            if matched:
                errors.append(
                    f"El articulo '{title[:50]}...' coincide con el keyword '{matched}' "
                    "que todavia figura en Proximamente de la pagina pilar. "
                    "Actualizar ia-en-paraguay.markdown: sacarlo de Proximamente y agregarlo a su pilar."
                )
                break
    return errors


def check_ecosistema(new_posts: list[str], staged_all: list[str]) -> tuple[list[str], list[str]]:
    errors = []
    warnings = []

    has_pillar = any("ia-en-paraguay.markdown" in f for f in staged_all)
    has_llms = any("llms.txt" in f for f in staged_all)
    has_entidades = any("entidades/" in f for f in staged_all)

    if new_posts and not has_pillar:
        errors.append(
            "Nuevo post detectado pero ia-en-paraguay.markdown no esta en el commit. "
            "Agregarlo: git add ia-en-paraguay.markdown"
        )
    if new_posts and not has_llms:
        errors.append(
            "Nuevo post detectado pero llms.txt no esta en el commit. "
            "Agregarlo: git add llms.txt"
        )
    if new_posts and not has_entidades:
        # Nota: entidades/ puede NO tener cambios si el articulo no introduce
        # ninguna entidad nueva. Se exige solo si la carpeta tiene archivos
        # modificados pendientes de stagear (evita bloquear por un no-cambio).
        ent_untracked = subprocess.run(
            ["git", "status", "--porcelain", "--", "entidades/", "grafo.json"],
            capture_output=True, text=True, cwd=REPO_DIR
        ).stdout.strip()
        if ent_untracked:
            errors.append(
                "Nuevo post detectado y entidades/ tiene cambios sin stagear. "
                "Ejecuta git add entidades/ grafo.json"
            )
    # Superficies derivadas (_data/cronologia|glosario|casos|directorio.yml) y
    # curadas de bajo churn (radar): NO se exigen por articulo.
    # Se actualizan solas si el articulo declara `hitos`/`glosario`/`casos`/`directorio`.

    errors.extend(check_proximamente(new_posts))
    return errors, warnings


def print_report(errors: list[str], warnings: list[str], post_name: str = ""):
    if post_name:
        print(f"\n  Validando: {post_name}")

    if errors:
        print(f"\n  {'='*50}")
        print(f"  ERRORES ({len(errors)}):")
        print(f"  {'='*50}")
        for e in errors:
            print(f"  X  {e}")

    if warnings:
        print(f"\n  ADVERTENCIAS ({len(warnings)}):")
        for w in warnings:
            print(f"  !  {w}")

    if not errors and not warnings:
        print(f"\n  [OK] Validacion superada")


def main():
    if "--check-internal-links" in sys.argv:
        deficient = find_posts_with_few_internal_links()
        stale = find_stale_internal_link_exceptions()
        _, invalid = load_internal_link_exceptions(REPO_DIR)
        if deficient or stale or invalid:
            if deficient:
                print("Enlaces internos insuficientes (<2) en articulos publicados:")
                for slug, count in deficient:
                    print(f"  {slug}: {count}")
            if stale:
                print("Excepciones obsoletas (el post ya cumple o no existe):")
                for slug in stale:
                    print(f"  {slug}")
            if invalid:
                print("Excepciones sin motivo/tarea documentados (no se aplican):")
                for slug in invalid:
                    print(f"  {slug}")
            sys.exit(EXIT_FAIL)
        print("OK: todos los articulos publicados tienen >=2 enlaces internos.")
        sys.exit(EXIT_PASS)

    # Acepta `--check ruta.md` y también `ruta.md` para que un path suelto
    # no termine en un exit 0 silencioso (falso positivo histórico).
    check_target = None
    if len(sys.argv) >= 3 and sys.argv[1] == "--check":
        check_target = sys.argv[2]
    elif len(sys.argv) == 2 and sys.argv[1].endswith(".md"):
        check_target = sys.argv[1]

    if check_target:
        post_path = os.path.join(REPO_DIR, check_target)
        ultimos_3 = get_last_n_posts(3)
        errors, warnings = check_post(post_path, ultimos_3)
        # `--check` debe correr el mismo gate de Próximamente que el hook;
        # antes solo validaba el post y dejaba pasar el desecho del ecosistema.
        errors.extend(check_proximamente([check_target]))
        print_report(errors, warnings, os.path.basename(post_path))
        sys.exit(EXIT_FAIL if errors else EXIT_PASS)

    staged_posts = get_staged_posts()
    new_posts = get_new_posts()
    staged_all = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True, cwd=REPO_DIR
    ).stdout.strip().split("\n")

    if not staged_posts:
        sys.exit(EXIT_PASS)

    ultimos_3 = get_last_n_posts(3)
    all_errors = []
    all_warnings = []

    print(f"\n  {'='*50}")
    print(f"  VALIDACION PRE-COMMIT - muchotexto.net")
    print(f"  {'='*50}")
    print(f"  Posts a publicar: {len(staged_posts)}")

    for post_file in staged_posts:
        post_path = os.path.join(REPO_DIR, post_file)
        errors, warnings = check_post(post_path, ultimos_3, require_cierre=(post_file in new_posts))
        all_errors.extend(errors)
        all_warnings.extend(warnings)
        print_report(errors, warnings, os.path.basename(post_file))

    e, w = check_ecosistema(new_posts, staged_all)
    all_errors.extend(e)
    all_warnings.extend(w)

    if e:
        print(f"\n  {'='*50}")
        print(f"  ERRORES DE ECOSISTEMA:")
        print(f"  {'='*50}")
        for err in e:
            print(f"  X  {err}")

    if all_errors:
        print(f"\n  {'='*50}")
        print(f"  [FAIL] Commit BLOQUEADO - corregi los errores antes de comitear")
        print(f"  {'='*50}")
        sys.exit(EXIT_FAIL)
    else:
        print(f"\n  [OK] Validacion superada - commit permitido")
        sys.exit(EXIT_PASS)


if __name__ == "__main__":
    main()
