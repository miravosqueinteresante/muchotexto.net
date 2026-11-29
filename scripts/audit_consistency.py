#!/usr/bin/env python3
"""
audit_consistency.py — Auditor de consistencia (READ-ONLY, stdlib only).

Hace cumplir el principio del proyecto: **un dato canonico = una unica fuente
de verdad**. Verifica que cada conteo/relacion derivable coincida con su fuente
y que las superficies publicadas usen la expresion dinamica (no copias).

No modifica ningun archivo. Exit 0 si todo es consistente; exit 1 si hay
hallazgos (ERROR). Pensado para correr local y, en una fase posterior, en CI.

Uso:
    python scripts/audit_consistency.py
    python scripts/audit_consistency.py --json
"""

import glob
import json
import os
import re
import subprocess
import sys
import unicodedata

from common import read

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ─── Fase 0: MAPA DE FUENTES (fuente unica -> consumidores) ──────────────────
# Cada conteo canonico declara su archivo fuente, su item de lista y las
# superficies que DEBEN consumirlo con una expresion dinamica (no literales).
CANON = {
    "entidades": {
        "file": "_data/entities.yml",
        "item": r"^- slug:",
        "consumers": {
            "_layouts/home.html": "site.data.entities | size",
            "_includes/grafo-observatorio.html": "site.data.entities | size",
            "ia-en-paraguay.markdown": "site.data.entities | size",
            "llms.txt": "site.data.entities | size",
        },
    },
    "normas": {
        "file": "_data/leyes.yml",
        "item": r"^- nombre:",
        "consumers": {
            "radar-legislativo.markdown": "site.data.leyes",
        },
    },
    "fuentes_news": {
        "file": "_data/fuentes.yml",
        "item": r"^- name:",
        "consumers": {
            "_layouts/home.html": "site.data.fuentes | size",
            "about.markdown": "site.data.fuentes | size",
            "como-trabajamos.markdown": "site.data.fuentes | size",
            "llms.txt": "site.data.fuentes | size",
        },
    },
    "indicadores": {
        "file": "_data/datos_publicos.json",
        "item": None,
        "consumers": {
            "_includes/datos-verificados.html": "datos_publicos.indicadores",
            "llms.txt": "datos_publicos.indicadores",
        },
    },
    "articulos": {
        "file": "_posts/",
        "item": None,
        "consumers": {
            "ia-en-paraguay.markdown": "p.pilar",
        },
    },
}

# Archivos internos que NUNCA deben publicarse (deben estar en exclude).
INTERNAL_FILES = [
    "AGENTS.md", "README.md", "borrador_media_kit.md",
    "analisis_junio_2026.md", "analisis_julio_2026.md",
    "pulso_july_16_31_structured.json",
    "squirrel-audit-report.md", "squirrel-audit-report-v2.md",
    "squirrel-audit-report-v3.md", "squirrel-audit-report-v4.md",
    "squirrel-audit-report-v5.md",
]

# Archivos fuente que NO se escanean (internos / locales-only / historicos).
IGNORE_REL = {
    "AGENTS.md", "README.md", "borrador_media_kit.md",
    "analisis_junio_2026.md", "analisis_julio_2026.md",
    "estrategia-seo-unificada-muchotexto.md",
}

# Articulos que NO son del cluster de analisis.
NON_ANALYSIS = {
    "2026-05-10-primer-articulo",
    "2026-06-10-que-es-realmente-el-futbol",
}


# Activos estaticos de raiz que SI deben publicarse (usados por el sitio).
PUBLISHED_ROOT_ASSETS = {
    "624a4302f1714f068e9851beb7b692f2.txt",
    "ads.txt",
    "robots.txt",
    "search.json",
    "grafo.json",
    "llms.txt",
    "llms-full.txt",
    "ai.txt",
}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def is_ignored(path):
    base = os.path.basename(path)
    if base in IGNORE_REL:
        return True
    if base.startswith(("squirrel-audit", "analisis_", "fix_")):
        return True
    return False


def scan_targets():
    files = (
        glob.glob(os.path.join(REPO, "*.markdown"))
        + glob.glob(os.path.join(REPO, "*.md"))
        + glob.glob(os.path.join(REPO, "_posts", "*.md"))
        + glob.glob(os.path.join(REPO, "_includes", "*.html"))
        + glob.glob(os.path.join(REPO, "_layouts", "*.html"))
        + [os.path.join(REPO, "llms.txt")]
    )
    return [f for f in files if os.path.exists(f) and not is_ignored(f)]


def count_items(path, pattern):
    if not pattern or not os.path.exists(path):
        return None
    rx = re.compile(pattern)
    return sum(1 for line in read(path).splitlines() if rx.match(line))


def count_indicators():
    p = os.path.join(REPO, "_data", "datos_publicos.json")
    data = json.loads(read(p))
    per = {}
    for ind in data.get("indicadores", []):
        eid = ind.get("entidad_id")
        per[eid] = per.get(eid, 0) + 1
    return per, len(data.get("indicadores", []))


def analysis_posts():
    posts = []
    for f in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        head = read(f)[:600]
        m = re.search(r"^categories:\s*\[?([^\]\n]+)\]?", head, re.M)
        if m and "articulos" in m.group(1):
            slug = os.path.basename(f)[:-3]
            if slug not in NON_ANALYSIS:
                posts.append(slug)
    return sorted(posts)


def load_config_exclude():
    """Devuelve el set de entradas bajo `exclude:` en _config.yml."""
    p = os.path.join(REPO, "_config.yml")
    if not os.path.exists(p):
        return set()
    lines = read(p).splitlines()
    entries = set()
    in_block = False
    for line in lines:
        if re.match(r"^exclude:\s*$", line):
            in_block = True
            continue
        if in_block:
            # termina en la proxima clave de nivel 0 (sin indentacion)
            if line and not line[0].isspace() and not line.startswith("#"):
                break
            m = re.match(r"^\s*-\s*(.+?)\s*$", line)
            if m:
                entries.add(m.group(1).strip())
    return entries


def check_post_urls(targets):
    findings = []
    rx = re.compile(r"\{%\s*post_url\s+([^\s%\}]+)\s*%\}")
    for path in targets:
        for m in rx.finditer(read(path)):
            slug = m.group(1)
            if not os.path.exists(os.path.join(REPO, "_posts", slug + ".md")):
                findings.append((os.path.basename(path), slug))
    return findings


def check_pillar_links():
    p = os.path.join(REPO, "ia-en-paraguay.markdown")
    if not os.path.exists(p):
        return []
    text = read(p)
    return [s for s in analysis_posts() if s not in text]


def _post_title(slug):
    f = os.path.join(REPO, "_posts", slug + ".md")
    if not os.path.exists(f):
        return None
    m = re.search(r"^title:\s*[\"'](.+?)[\"']", read(f), re.M)
    return m.group(1).strip() if m else None


STOPWORDS_PROX = {
    "para", "como", "esta", "entre", "sobre", "desde", "ante", "hacia",
    "tiene", "cada", "vez", "mucho", "que", "los", "las", "una", "por",
    "con", "del", "más",
}


def _tokens(text):
    """Tokens significativos, sin acentos ni ruido, para comparar titulos."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
    return {w for w in re.findall(r"\w+", plain) if len(w) >= 4 and w not in STOPWORDS_PROX}


def check_pillar_pendientes():
    """Articulos publicados bajo un bloque 'Próximamente' del pilar.

    Detecta tanto enlaces `post_url` como entradas en texto plano: el titulo
    de trabajo de una idea suele cambiar al publicarse, por eso se compara
    por solapamiento de tokens y no por igualdad literal.
    """
    p = os.path.join(REPO, "ia-en-paraguay.markdown")
    if not os.path.exists(p):
        return []
    publicados = {}
    for slug in analysis_posts():
        publicados[slug] = _post_title(slug)
    findings = []
    in_prox = False
    for line in read(p).splitlines():
        s = line.strip()
        if s.startswith("## ") or s.startswith("---"):
            in_prox = False
            continue
        if "Próximamente" in s:
            in_prox = True
            continue
        if not in_prox:
            continue

        for m in re.finditer(r"\{%\s*post_url\s+([^\s%\}]+)\s*%\}", s):
            if m.group(1) in publicados:
                findings.append(m.group(1))

        candidatos = _tokens(re.sub(r"\{%.*?%\}", "", s))
        if len(candidatos) < 2:
            continue
        for slug, title in publicados.items():
            if not title:
                continue
            tokens = _tokens(title)
            if not tokens:
                continue
            compartidos = candidatos & tokens
            if (len(compartidos) >= 2
                    and len(compartidos) / min(len(candidatos), len(tokens)) >= 0.5):
                findings.append(f"{slug} (texto: {s})")
                break
    return sorted(set(findings))


def check_pillar_titles():
    """El anchor del enlace en el pilar debe coincidir con el title del post."""
    p = os.path.join(REPO, "ia-en-paraguay.markdown")
    if not os.path.exists(p):
        return []
    findings = []
    rx = re.compile(r"\[([^\]]+)\]\(\{%\s*post_url\s+([^\s%\}]+)\s*%\}\)")
    for m in rx.finditer(read(p)):
        anchor = m.group(1).strip()
        slug = m.group(2)
        title = _post_title(slug)
        if title and title != anchor:
            findings.append((slug, title, anchor))
    return findings


def check_llms_links():
    """Articulos de analisis que no figuran en llms.txt (por slug de URL)."""
    p = os.path.join(REPO, "llms.txt")
    if not os.path.exists(p):
        return []
    text = read(p)
    missing = []
    for full in analysis_posts():
        slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", full)
        if slug not in text:
            missing.append(full)
    return missing


def check_llms_titles():
    """El anchor del enlace en llms.txt debe coincidir con el title del post."""
    p = os.path.join(REPO, "llms.txt")
    if not os.path.exists(p):
        return []
    findings = []
    rx = re.compile(r"\[([^\]]+)\]\(https://muchotexto\.net/articulos/\d{4}/\d{2}/\d{2}/([a-z0-9-]+)/\)")
    for m in rx.finditer(read(p)):
        anchor = m.group(1).strip()
        slug = m.group(2)
        matches = glob.glob(os.path.join(REPO, "_posts", "*-" + slug + ".md"))
        if not matches:
            continue
        title = _post_title(os.path.basename(matches[0])[:-3])
        if title and title != anchor:
            findings.append((slug, title, anchor))
    return findings


def check_posts_faq():
    """Articulos de analisis sin FAQ schema (JSON-LD FAQPage)."""
    findings = []
    for full in analysis_posts():
        if "FAQPage" not in read(os.path.join(REPO, "_posts", full + ".md")):
            findings.append(full)
    return findings


def check_posts_pillar_link():
    """Articulos de analisis sin enlace a la pagina pilar."""
    findings = []
    for full in analysis_posts():
        if "/ia-en-paraguay/" not in read(os.path.join(REPO, "_posts", full + ".md")):
            findings.append(full)
    return findings


def check_posts_desc_ellipsis():
    """description/resumen que terminan en '...' (regla: la meta SEO no se trunca)."""
    findings = []
    for full in analysis_posts():
        txt = read(os.path.join(REPO, "_posts", full + ".md"))
        for field in ("description", "resumen"):
            m = re.search(rf'^{field}:\s*"([^"]*)"', txt, re.M)
            if m and m.group(1).rstrip().endswith(("...", "…")):
                findings.append((full, field))
    return findings


def check_dup_frontmatter_keys():
    """Claves repetidas en el front matter: YAML toma la ultima en silencio,
    asi que un 'description:' duplicado publica un valor distinto al editado."""
    findings = []
    for path in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        txt = read(path)
        m = re.match(r"---\s*\n(.*?)\n---", txt, re.S)
        if not m:
            continue
        seen, dups = set(), []
        for key in re.findall(r"^([a-zA-Z_]+):", m.group(1), re.M):
            if key in seen and key not in dups:
                dups.append(key)
            seen.add(key)
        if dups:
            findings.append((os.path.basename(path), dups))
    return findings


def parse_named_url_yaml(path, key="name"):
    """Extrae un set de (name, url) de un YAML de lista simple."""
    items = []
    name = None
    for line in read(path).splitlines():
        s = line.strip()
        if s.startswith("- " + key + ":"):
            name = s.split(":", 1)[1].strip().strip('"')
        elif s.startswith("url:") and name:
            items.append((name, s.split(":", 1)[1].strip().strip('"')))
            name = None
    return set(items)


def pulso_fallback_feeds():
    """Set de (name, url) del fallback inline en pulso_diario.py."""
    p = os.path.join(REPO, "scripts", "pulso_diario.py")
    if not os.path.exists(p):
        return set()
    m = re.search(r"_RSS_FEEDS_FALLBACK\s*=\s*\[(.*?)\]", read(p), re.S)
    if not m:
        return set()
    return set(re.findall(r'\("([^"]+)",\s*"(https?://[^"]+)"\)', m.group(1)))


def tracked_root_docs():
    """Docs (md/markdown/json/txt) trackeados en la raiz del repo."""
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=REPO, capture_output=True, text=True, timeout=20
        ).stdout
    except Exception:
        return []
    exts = (".md", ".markdown", ".json", ".txt")
    return [
        f for f in out.splitlines()
        if "/" not in f and not f.startswith(".") and f.lower().endswith(exts)
    ]


def root_docs_published():
    """Docs de raiz que Jekyll publicaria sin estar excluidos ni ser paginas."""
    excluded = load_config_exclude()
    findings = []
    for f in tracked_root_docs():
        if f in excluded or f in PUBLISHED_ROOT_ASSETS:
            continue
        p = os.path.join(REPO, f)
        head = read(p).lstrip() if os.path.exists(p) else ""
        if head.startswith("---"):  # es una pagina con front matter
            continue
        findings.append(f)
    return findings


def check_hitos():
    """Valida los `hitos` declarados en el front matter de los articulos.

    Devuelve None si PyYAML no esta disponible (no verificable), o una lista
    de (archivo, mensaje) con los hitos invalidos."""
    try:
        import yaml
    except ImportError:
        return None
    findings = []
    for f in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", read(f), re.S)
        if not m:
            continue
        try:
            data = yaml.safe_load(m.group(1)) or {}
        except Exception:
            continue
        hitos = data.get("hitos")
        if not hitos:
            continue
        for h in hitos:
            if not isinstance(h, dict):
                findings.append((os.path.basename(f), "un hito no es un mapa fecha/texto"))
                continue
            fecha = str(h.get("fecha", "")).strip()
            texto = str(h.get("texto", "")).strip()
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", fecha):
                findings.append((os.path.basename(f), f"fecha invalida {fecha!r} (usar YYYY-MM-DD)"))
            if not texto:
                findings.append((os.path.basename(f), "hito sin 'texto'"))
    return findings


def check_glosario_terms():
    """Valida los `glosario` declarados en el front matter de los articulos."""
    try:
        import yaml
    except ImportError:
        return None
    findings = []
    for f in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", read(f), re.S)
        if not m:
            continue
        try:
            data = yaml.safe_load(m.group(1)) or {}
        except Exception:
            continue
        terms = data.get("glosario")
        if not terms:
            continue
        for t in terms:
            if not isinstance(t, dict):
                findings.append((os.path.basename(f), "un termino no es un mapa termino/definicion"))
                continue
            termino = str(t.get("termino", "")).strip()
            if not termino:
                findings.append((os.path.basename(f), "termino sin 'termino'"))
            if not str(t.get("definicion", "")).strip():
                findings.append((os.path.basename(f), f"termino {termino!r} sin 'definicion'"))
    return findings


def check_casos():
    """Valida los `casos` declarados en el front matter de los articulos."""
    try:
        import yaml
    except ImportError:
        return None
    findings = []
    for f in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", read(f), re.S)
        if not m:
            continue
        try:
            data = yaml.safe_load(m.group(1)) or {}
        except Exception:
            continue
        casos = data.get("casos")
        if not casos:
            continue
        for c in casos:
            if not isinstance(c, dict):
                findings.append((os.path.basename(f), "un caso no es un mapa texto/tema"))
                continue
            if not str(c.get("texto", "")).strip():
                findings.append((os.path.basename(f), "caso sin 'texto'"))
    return findings


def check_directorio():
    """Valida los `directorio` declarados en el front matter de los articulos."""
    try:
        import yaml
    except ImportError:
        return None
    findings = []
    for f in glob.glob(os.path.join(REPO, "_posts", "*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", read(f), re.S)
        if not m:
            continue
        try:
            data = yaml.safe_load(m.group(1)) or {}
        except Exception:
            continue
        entries = data.get("directorio")
        if not entries:
            continue
        for e in entries:
            if not isinstance(e, dict):
                findings.append((os.path.basename(f), "una entrada no es un mapa nombre/descripcion"))
                continue
            nombre = str(e.get("nombre", "")).strip()
            if not nombre:
                findings.append((os.path.basename(f), "entrada sin 'nombre'"))
            if not str(e.get("descripcion", "")).strip():
                findings.append((os.path.basename(f), f"entrada {nombre!r} sin 'descripcion'"))
    return findings


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    errors = []
    info = []

    # INV-1: conteos fuente vs consumidores dinamicos
    for name, spec in CANON.items():
        src = os.path.join(REPO, spec["file"])
        n = count_items(src, spec["item"]) if spec["item"] else None
        for rel, expr in spec["consumers"].items():
            target = os.path.join(REPO, rel)
            if not os.path.exists(target):
                errors.append(f"[INV-1] consumidor declarado inexistente: {rel} (para {name})")
                continue
            if norm(expr) not in norm(read(target)):
                errors.append(
                    f"[INV-1] {rel} no usa la expresion dinamica '{expr}' para '{name}' "
                    f"(posible copia hardcodeada). Fuente: {spec['file']}"
                )
        if n is not None:
            info.append(f"{name}: {n} (fuente {spec['file']})")

    # INV-2: entidades <-> nodos del grafo
    n_entities = count_items(os.path.join(REPO, "_data/entities.yml"), r"^- slug:")
    grafo = os.path.join(REPO, "grafo.json")
    n_nodes = len(json.loads(read(grafo)).get("nodes", [])) if os.path.exists(grafo) else None
    if n_entities is not None and n_nodes is not None and n_entities != n_nodes:
        errors.append(
            f"[INV-2] entities.yml={n_entities} pero grafo.json={n_nodes} nodos. "
            f"Regenerar: python scripts/build_entities.py"
        )

    # INV-3: indicadores por entidad
    per, total = count_indicators()
    if total == 0:
        errors.append("[INV-3] _data/datos_publicos.json no tiene indicadores")
    info.append(f"indicadores: {total} {per}")

    # INV-4: pulso lee fuentes.yml
    pulso = os.path.join(REPO, "scripts/pulso_diario.py")
    if os.path.exists(pulso) and "fuentes.yml" not in read(pulso):
        errors.append("[INV-4] pulso_diario.py no lee _data/fuentes.yml")

    # INV-5: articulos de analisis
    posts = analysis_posts()
    info.append(f"articulos de analisis: {len(posts)}")

    # INV-6: documentos internos excluidos del build
    excluded = load_config_exclude()
    for f in INTERNAL_FILES:
        if f not in excluded:
            errors.append(f"[INV-6] '{f}' no esta en el exclude de _config.yml (puede publicarse)")

    # INV-7: post_url resuelven
    targets = scan_targets()
    for base, slug in check_post_urls(targets):
        errors.append(f"[INV-7] {base}: post_url '{slug}' no existe en _posts/")

    # INV-8: pilar enlaza todos los analisis
    for slug in check_pillar_links():
        errors.append(f"[INV-8] ia-en-paraguay.markdown no enlaza el articulo '{slug}'")

    # INV-15: articulos publicados no deben figurar bajo 'Próximamente' del pilar
    for slug in check_pillar_pendientes():
        errors.append(f"[INV-15] ia-en-paraguay.markdown: articulo publicado '{slug}' figura bajo 'Próximamente'")

    # INV-16: el anchor del enlace en el pilar debe coincidir con el title del post
    for slug, title, anchor in check_pillar_titles():
        errors.append(
            f"[INV-16] ia-en-paraguay.markdown: enlace '{anchor}' no coincide con "
            f"el title del post '{title}' ({slug})"
        )

    # INV-17: llms.txt enlaza todos los analisis y con títulos correctos
    for slug in check_llms_links():
        errors.append(f"[INV-17] llms.txt no enlaza el articulo '{slug}'")
    for slug, title, anchor in check_llms_titles():
        errors.append(
            f"[INV-17] llms.txt: enlace '{anchor}' no coincide con "
            f"el title del post '{title}' ({slug})"
        )

    # INV-18: todo analisis lleva FAQ schema (JSON-LD FAQPage)
    for slug in check_posts_faq():
        errors.append(f"[INV-18] '{slug}': falta FAQ schema (FAQPage)")

    # INV-19: todo analisis enlaza a la pagina pilar
    for slug in check_posts_pillar_link():
        errors.append(f"[INV-19] '{slug}': falta enlace a /ia-en-paraguay/")

    # INV-20: description/resumen no terminan en '...'
    for slug, field in check_posts_desc_ellipsis():
        errors.append(f"[INV-20] '{slug}': el campo '{field}' termina en '...'")

    # INV-21: sin claves duplicadas en el front matter
    for slug, keys in check_dup_frontmatter_keys():
        errors.append(
            f"[INV-21] '{slug}': claves duplicadas en front matter: {', '.join(keys)}"
        )

    # INV-9: _data/fuentes.yml == fallback inline de pulso_diario.py
    yml_feeds = parse_named_url_yaml(os.path.join(REPO, "_data/fuentes.yml"))
    py_feeds = pulso_fallback_feeds()
    if yml_feeds != py_feeds:
        only_yml = yml_feeds - py_feeds
        only_py = py_feeds - yml_feeds
        errors.append(
            "[INV-9] _data/fuentes.yml y el fallback de pulso_diario.py divergen. "
            f"Solo en YAML: {sorted(only_yml)}. Solo en PY: {sorted(only_py)}"
        )

    # INV-10: ningun doc interno de raiz se publica sin excluir
    for f in root_docs_published():
        errors.append(
            f"[INV-10] '{f}' esta trackeado en la raiz, no es pagina y no esta en el "
            f"exclude de _config.yml -> se publicaria. Excluirlo o moverlo."
        )

    # INV-11: hitos declarados en articulos son validos
    hitos_findings = check_hitos()
    if hitos_findings is None:
        info.append("INV-11 omitido: PyYAML no disponible")
    else:
        for base, msg in hitos_findings:
            errors.append(f"[INV-11] {base}: hito invalido — {msg}")

    # INV-12: terminos de glosario declarados en articulos son validos
    glos_findings = check_glosario_terms()
    if glos_findings is None:
        info.append("INV-12 omitido: PyYAML no disponible")
    else:
        for base, msg in glos_findings:
            errors.append(f"[INV-12] {base}: termino de glosario invalido — {msg}")

    # INV-13: casos declarados en articulos son validos
    casos_findings = check_casos()
    if casos_findings is None:
        info.append("INV-13 omitido: PyYAML no disponible")
    else:
        for base, msg in casos_findings:
            errors.append(f"[INV-13] {base}: caso invalido — {msg}")

    # INV-14: entradas de directorio declaradas en articulos son validas
    dir_findings = check_directorio()
    if dir_findings is None:
        info.append("INV-14 omitido: PyYAML no disponible")
    else:
        for base, msg in dir_findings:
            errors.append(f"[INV-14] {base}: entrada de directorio invalida — {msg}")

    report = {"errors": errors, "info": info, "scanned_files": [os.path.relpath(t, REPO) for t in targets]}

    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if errors else 0

    print("=" * 70)
    print("AUDITOR DE CONSISTENCIA — muchotexto.net")
    print("=" * 70)
    for line in info:
        print("  ·", line)
    print()
    if errors:
        print(f"HALLAZGOS: {len(errors)} error(es)")
        for e in errors:
            print("  ✗", e)
    else:
        print("OK — sin inconsistencias detectadas.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())