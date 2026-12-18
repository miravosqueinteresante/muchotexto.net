#!/usr/bin/env python3
"""
Build entity pages for muchotexto.net (v2 — quality rewrite).

Key improvements over v1:
- Articles matched by entity name in title + first 800 chars of body (not full body)
- Context extracted by paragraph, not arbitrary char offset
- URLs from observatory pages are accent-normalized to match deployed URLs
- Observatory entries are grouped by source page in layout
"""

import os
import re
import json
import yaml
from datetime import datetime, timezone, timedelta
from collections import defaultdict

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(REPO_DIR, "_posts")
ENTITIES_DIR = os.path.join(REPO_DIR, "entidades")
DATA_FILE = os.path.join(REPO_DIR, "_data", "entities.yml")
OBSERVATORY_PAGES = {
    "glosario": os.path.join(REPO_DIR, "glosario.markdown"),
    "cronologia": os.path.join(REPO_DIR, "cronologia.markdown"),
    "directorio": os.path.join(REPO_DIR, "directorio.markdown"),
    "regulacion": os.path.join(REPO_DIR, "_data", "leyes.yml"),
    "casos-de-uso": os.path.join(REPO_DIR, "casos-de-uso.markdown"),
}

PARAGUAY_TZ = timezone(timedelta(hours=-4))
BODY_SCAN_LIMIT = 800  # Only scan first N chars of body for entity mentions
MAX_RESULTS = 12


# ─── Accent normalization ────────────────────────────────────────────────

def strip_accents(text):
    """Remove accents from text (used for URL matching, never for display)."""
    replacements = {
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ü': 'u', 'ñ': 'n',
        'Á': 'A', 'É': 'E', 'Í': 'I', 'Ó': 'O', 'Ú': 'U', 'Ü': 'U', 'Ñ': 'N',
    }
    result = text
    for accented, plain in replacements.items():
        result = result.replace(accented, plain)
    return result


def safe_pattern(text):
    """Case-insensitive AND accent-insensitive regex pattern."""
    normalized = strip_accents(text)
    return re.compile(re.escape(normalized), re.IGNORECASE)


# ─── Frontmatter ─────────────────────────────────────────────────────────

def parse_frontmatter(content):
    content = content.lstrip('\ufeff').replace('\r\n', '\n')
    m = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if not m:
        return {}
    fm = {}
    for line in m.group(1).split('\n'):
        if ':' in line:
            key, _, val = line.partition(':')
            fm[key.strip()] = val.strip().strip('"').strip("'")
    return fm


def build_post_url(fname, categories, permalink=None):
    permalink = str(permalink or "").strip()
    if permalink:
        return permalink if permalink.endswith("/") else permalink + "/"
    date_match = re.match(r'(\d{4})-(\d{2})-(\d{2})-(.+)\.md$', fname)
    if not date_match:
        return f"/{categories.strip()}/{fname.replace('.md', '/')}"
    y, m, d, slug = date_match.groups()
    cat = categories.strip().strip('[]') if categories.strip() else "articulos"
    return f"/{cat}/{y}/{m}/{d}/{slug}/"


def clean_title(title_str, fallback_fname):
    if title_str and title_str != fallback_fname:
        cleaned = title_str.strip().strip('"').strip("'")
        if len(cleaned) > 5:
            return cleaned
    parts = fallback_fname.replace('.md', '').split('-')
    if len(parts) > 3 and parts[0].isdigit() and len(parts[0]) == 4:
        parts = parts[3:]
    return ' '.join(word.capitalize() for word in parts if word)


# ─── Article matching ────────────────────────────────────────────────────

def extract_paragraph_containing(body, pattern, max_len=250):
    """Extract the paragraph that contains the match, skipping JSON-LD and HTML blocks."""
    # Skip JSON-LD script blocks and HTML
    clean_body = body
    clean_body = re.sub(r'<script\s[^>]*>.*?</script>', '', clean_body, flags=re.DOTALL | re.IGNORECASE)
    clean_body = re.sub(r'<[^>]+>', '', clean_body)

    # Pattern is accent-insensitive; search over normalized text but slice original
    clean_body_norm = strip_accents(clean_body)
    m = pattern.search(clean_body_norm)
    if not m:
        return ""
    match_pos = m.start()

    # Find paragraph boundaries in clean body
    para_start = clean_body.rfind('\n\n', 0, max(0, match_pos))
    para_start = para_start + 2 if para_start != -1 else 0
    para_end = clean_body.find('\n\n', match_pos)
    para_end = para_end if para_end != -1 else min(len(clean_body), match_pos + 300)

    snippet = clean_body[para_start:para_end].strip()
    snippet = re.sub(r'\s+', ' ', snippet)
    snippet = snippet.replace('"', "'")
    snippet = snippet.replace(':', ';')
    if len(snippet) > max_len:
        snippet = snippet[:snippet.rfind(' ', 0, max_len)] + "..."
    return snippet


def find_mentions_in_posts(entity_name):
    """Find articulos posts where entity name appears in title or first BODY_SCAN_LIMIT chars.
    Also tries full_name as fallback for matching."""
    entity_pat = safe_pattern(entity_name)
    results = []

    for fname in sorted(os.listdir(POSTS_DIR)):
        if not fname.endswith('.md'):
            continue
        fpath = os.path.join(POSTS_DIR, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
        except UnicodeDecodeError:
            continue

        content = content.lstrip('\ufeff')
        fm = parse_frontmatter(content)
        categories = fm.get("categories", "articulos")
        if 'articulos' not in categories:
            continue

        title = clean_title(fm.get("title", ""), fname)
        url = build_post_url(fname, categories, fm.get("permalink"))

        # Check: entity name in title?
        title_match = entity_pat.search(strip_accents(title))

        # Check: entity name in body
        body = content.split('---', 2)[-1] if content.startswith('---') else content
        body_head = strip_accents(body[:BODY_SCAN_LIMIT])
        body_match = entity_pat.search(body_head)

        if not title_match and not body_match:
            continue

        score = 3 if title_match else 1
        context = extract_paragraph_containing(body, entity_pat)
        results.append({
            "title": title, "url": url, "date": fm.get("date", ""),
            "context": context, "score": score,
        })

    results.sort(key=lambda a: (-a["score"], a.get("date", "")))
    seen = set()
    unique = []
    for item in results:
        if item["url"] not in seen:
            seen.add(item["url"])
            unique.append(item)
    return unique[:MAX_RESULTS]


# Siglas que coinciden con palabras comunes del español: solo se busca el nombre completo.
AMBIGUOUS_ENTITY_NAMES = {"UNA"}


def match_names(name, name_full):
    """Nombres a buscar para una entidad, en orden de especificidad."""
    if name in AMBIGUOUS_ENTITY_NAMES:
        return [name_full] if name_full != name else []
    return [name] if name_full == name else [name, name_full]


# ─── Observatory cross-references ────────────────────────────────────────

def fix_url(url):
    """Strip accents from URLs extracted from markdown (deployed URLs have no accents)."""
    if url.startswith('/'):
        return strip_accents(url)
    return url


def load_observatory_entries():
    """Extract entries from observatory pages grouped by source."""
    entries = {"glosario": [], "cronologia": [], "directorio": [],
               "regulacion": [], "casos-de-uso": []}

    patterns = {
        "glosario": re.compile(r'^\*\*(.+?)\*\*\s*[-—]\s*(.+)$', re.MULTILINE),
        "cronologia": re.compile(r'^- \*\*(\d{4})\*\*\s*[-—]\s*(.+)$', re.MULTILINE),
        "directorio": re.compile(r'^- \*\*\[(.+?)\]\((.+?)\)\*\*\s*[-—]\s*(.+)$', re.MULTILINE),
        "casos-de-uso": re.compile(r'^- \*\*\[(.+?)\]\((.+?)\)\*\*\s*[-—]\s*(.+)$', re.MULTILINE),
    }

    def clean_context(text):
        """Strip markdown links and formatting from context text."""
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)
        return text.strip()

    def truncate(text, max_len=200):
        """Truncate at word boundary."""
        text = text.strip()
        if len(text) <= max_len:
            return text
        cut = text.rfind(' ', 0, max_len)
        return text[:cut] + "..." if cut > 0 else text[:max_len] + "..."

    for page_name, fpath in OBSERVATORY_PAGES.items():
        if not os.path.exists(fpath):
            continue
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        body = content.split('---', 2)[-1] if content.startswith('---') else content

        if page_name == "glosario":
            # El glosario es derivado: se lee de _data/glosario.yml
            # (generado por build_glosario.py desde el seed + terminos de articulos).
            glos = os.path.join(REPO_DIR, "_data", "glosario.yml")
            if os.path.exists(glos):
                with open(glos, "r", encoding="utf-8") as gf:
                    data = yaml.safe_load(gf) or []
                for grupo in data:
                    for t in grupo.get("terminos", []):
                        term = str(t.get("termino", "")).strip()
                        definition = clean_context(str(t.get("definicion", "")).strip())
                        url = fix_url(t["link"]) if t.get("link") else "/glosario/"
                        entries["glosario"].append({"term": term, "url": url, "context": definition})
            continue

        elif page_name == "cronologia":
            # La cronologia es derivada: se lee de _data/cronologia.yml
            # (generado por build_cronologia.py desde el seed + hitos de articulos).
            crono = os.path.join(REPO_DIR, "_data", "cronologia.yml")
            if os.path.exists(crono):
                with open(crono, "r", encoding="utf-8") as cf:
                    data = yaml.safe_load(cf) or []
                for grupo in data:
                    for item in grupo.get("items", []):
                        label = str(item.get("fecha", "")).strip()
                        desc = clean_context(str(item.get("texto", "")).strip())
                        link_match = re.search(r'\[(.+?)\]\((.+?)\)', desc)
                        url = fix_url(link_match.group(2)) if link_match else "/cronologia/"
                        entries["cronologia"].append({"label": label, "url": url, "context": desc})
            continue

        elif page_name == "casos-de-uso":
            # Derivado de _data/casos.yml (build_casos.py)
            casos_f = os.path.join(REPO_DIR, "_data", "casos.yml")
            if os.path.exists(casos_f):
                with open(casos_f, "r", encoding="utf-8") as cf:
                    data = yaml.safe_load(cf) or []
                for grupo in data:
                    for c in grupo.get("casos", []):
                        titulo = str(c.get("titulo", "")).strip()
                        desc = clean_context(str(c.get("texto", "")).strip())
                        url = fix_url(c["url"]) if c.get("url") else "/casos-de-uso/"
                        entries["casos-de-uso"].append({"label": titulo, "url": url, "context": desc})
            continue

        elif page_name == "directorio":
            # Derivado de _data/directorio.yml (build_directorio.py)
            dir_f = os.path.join(REPO_DIR, "_data", "directorio.yml")
            if os.path.exists(dir_f):
                with open(dir_f, "r", encoding="utf-8") as df:
                    data = yaml.safe_load(df) or []
                for grupo in data:
                    for it in grupo.get("items", []):
                        nombre = str(it.get("nombre", "")).strip()
                        desc = clean_context(str(it.get("descripcion", "")).strip())
                        url = fix_url(it["url"]) if it.get("url") else "/directorio/"
                        entries["directorio"].append({"label": nombre, "url": url, "context": desc})
            continue

        elif page_name == "regulacion":
            # Fuente única del radar legislativo.
            leyes_f = os.path.join(REPO_DIR, "_data", "leyes.yml")
            if os.path.exists(leyes_f):
                with open(leyes_f, "r", encoding="utf-8") as lf:
                    data = yaml.safe_load(lf) or []
                for ley in data:
                    nombre = str(ley.get("nombre", "")).strip()
                    desc = clean_context(str(ley.get("nota", "")).strip())
                    url = fix_url(str(ley.get("articulo", "") or "")) or "/radar-legislativo/"
                    entries["regulacion"].append({"label": nombre, "url": url, "context": desc})
            continue

        else:
            pat = patterns[page_name]
            for m in pat.finditer(body):
                name = m.group(1).strip()
                url = fix_url(m.group(2).strip())
                desc = clean_context(m.group(3).strip())
                entries[page_name].append({"label": name, "url": url, "context": desc})

    return entries


def match_entity_in_observatory(entity_name, obs_entries):
    """Find observatory entries mentioning the entity name.
    - glosario/directorio: match in term/label only
    - cronologia/radar/casos-de-uso: match in full text OR in linked article content"""
    name_lower = strip_accents(entity_name).lower()
    matches = {"glosario": [], "cronologia": [], "directorio": [],
               "regulacion": [], "casos-de-uso": []}

    for page_name, entries in obs_entries.items():
        for entry in entries:
            if page_name in ("glosario", "directorio"):
                label = entry.get("term", entry.get("label", ""))
                if name_lower not in strip_accents(label).lower():
                    continue
            else:
                # Match in entry text
                search = f"{entry.get('term', '')} {entry.get('label', '')} {entry.get('context', '')}"
                if name_lower not in strip_accents(search).lower():
                    # For casos-de-uso only: also check linked article
                    if page_name == "casos-de-uso" and entry.get("url", "").startswith("/articulos/"):
                        if not _article_mentions(entity_name, entry["url"]):
                            continue
                    else:
                        continue
            matches[page_name].append(entry)
    return matches


def _article_mentions(entity_name, article_url):
    """Check if a linked article mentions the entity by name in first 1500 chars."""
    name_lower = strip_accents(entity_name).lower()
    parts = article_url.strip("/").split("/")
    if len(parts) < 4:
        return False
    slug = parts[-1]
    for fname in os.listdir(POSTS_DIR):
        if fname.endswith(f"-{slug}.md"):
            fpath = os.path.join(POSTS_DIR, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    content = f.read().lstrip('\ufeff')
                body = content.split('---', 2)[-1] if content.startswith('---') else content
                if name_lower in strip_accents(body[:1500]):
                    return True
            except (OSError, UnicodeDecodeError):
                pass
            break
    return False


# ─── Grafo del Observatorio ──────────────────────────────────────────────

def law_keys(text):
    """Split a related_laws string into stable (key, label) pairs.

    ponytail: fuzzy matching by normalized key, not exact string. One entry
    like "Ley 7599 y Decreto 6034" yields two keys. Ceiling: laws mentioned
    without a number fall back to the whole lowercase string.
    """
    t = strip_accents(text).strip()
    found = []
    if 'Anexo C' in t:
        found.append(('anexo-c', 'Anexo C del Tratado de Itaipú'))
    if 'Tarifa' in t and 'Itaip' in t:
        found.append(('tarifa-itaipu', 'Tarifa de Itaipú 2024-2026'))
    for m in re.finditer(r'Ley\s+(\d{3,5})', t):
        found.append((f'ley-{m.group(1)}', f'Ley {m.group(1)}'))
    for m in re.finditer(r'Decreto\s+(\d{3,5})', t):
        found.append((f'decreto-{m.group(1)}', f'Decreto {m.group(1)}'))
    if 'Ciberseguridad' in t:
        found.append(('estrategia-ciberseguridad', 'Estrategia Nacional de Ciberseguridad'))
    if not found:
        norm = re.sub(r'\s+', ' ', t).lower()
        found.append((norm, text.strip()))
    return found


def merge_manual_articles(related, entity):
    """Agrega o corrige artículos curados que el escaneo de 800 chars no captura."""
    manual = entity.get("manual_articles") or []
    by_url = {art["url"]: art for art in related}
    for art in manual:
        url = str(art.get("url", "")).strip()
        title = str(art.get("title", "")).strip()
        if not url or not title:
            continue
        context = str(art.get("context", "")).strip()
        if url in by_url:
            if context:
                by_url[url]["context"] = context
            by_url[url]["score"] = 2
            continue
        related.append({
            "title": title,
            "url": url,
            "date": str(art.get("date", "")),
            "context": context,
            "score": 2,
        })
        by_url[url] = related[-1]
    related.sort(key=lambda a: (-a.get("score", 0), a.get("date", "")))
    return related


def compute_graph(entities, entity_articles, entity_laws):
    """Nodes = entities. Edges = shared article (exact URL) or shared law (key)."""
    nodes = []
    for e in entities:
        nodes.append({
            "slug": e["slug"],
            "name": e["name"],
            "name_full": e.get("name_full", e["name"]),
            "category": e.get("category", ""),
            "url": f"/entidades/{e['slug']}/",
        })

    edges = []
    slugs = [e["slug"] for e in entities]
    for i in range(len(slugs)):
        arts_i = {a["url"]: a.get("title", "") for a in entity_articles.get(slugs[i], [])}
        laws_i = dict(entity_laws.get(slugs[i], []))
        for j in range(i + 1, len(slugs)):
            s, t = slugs[i], slugs[j]
            arts_j = entity_articles.get(slugs[j], [])
            for a in arts_j:
                if a["url"] in arts_i:
                    edges.append({"source": s, "target": t, "type": "articulo", "label": a.get("title", a["url"])})
            laws_j = dict(entity_laws.get(slugs[j], []))
            for key in set(laws_i) & set(laws_j):
                edges.append({"source": s, "target": t, "type": "ley", "label": laws_i[key]})

    return {"nodes": nodes, "edges": edges}


# ─── Page generation ─────────────────────────────────────────────────────

def generate_entity_page(entity, related_articles, obs_matches):
    slug = entity["slug"]
    name = entity["name"]
    name_full = entity.get("name_full", name)
    description = entity["description"].strip()
    category = entity.get("category", "")
    now = datetime.now(PARAGUAY_TZ)
    today = now.strftime("%Y-%m-%d")

    # Título SEO: el <title> renderizado es "{title} | muchotexto.net" (17 chars);
    # el front matter debe quedar en 13-43 para un total de 30-60.
    seo_title = name_full if 13 <= len(name_full) <= 43 else f"{name} | Observatorio de IA en Paraguay"
    if len(seo_title) > 43:
        seo_title = f"{name} | IA en Paraguay"[:43]
    if len(seo_title) < 13:
        seo_title = f"{name_full} — Observatorio de IA"[:43]

    lines = []
    lines.append("---")
    lines.append("layout: entidad")
    lines.append(f'title: "{seo_title}"')
    # meta description 120-160: primero la descripción específica de la entidad;
    # si no entra en el rango, el template del observatorio.
    flat = re.sub(r"\s+", " ", description).strip()
    desc = f"{name}: {flat}"
    if len(desc) > 160:
        cut = desc.rfind(" ", 0, 160)
        desc = desc[:cut] if cut >= 120 else desc[:160]
    if len(desc) < 120:
        desc = (f"Perfil de {name} en el Observatorio de IA en Paraguay: "
                f"artículos, leyes y datos verificables sobre {name_full}.")
    if len(desc) < 120:
        desc = desc[:-1] + ", con fuentes primarias locales."
    if len(desc) > 160:
        desc = (f"Perfil de {name} en el Observatorio de IA en Paraguay: "
                f"artículos, leyes, datos verificables y fuentes primarias locales.")
    lines.append("description: >")
    lines.append(f"  {desc}")
    lines.append(f"permalink: /entidades/{slug}/")
    lines.append(f"last_modified_at: {today}")
    lines.append(f"entity_id: {slug}")
    lines.append(f"entity_name: {name}")
    lines.append(f"entity_name_full: {name_full}")
    lines.append("entity_description: >")
    for desc_line in description.split('\n'):
        stripped = desc_line.strip()
        if stripped:
            lines.append(f"  {stripped}")
    lines.append(f"entity_category: {category}")
    if entity.get("schema_type"):
        lines.append(f"entity_schema_type: {entity['schema_type']}")
    if entity.get("url_oficial"):
        lines.append(f"entity_url: {entity['url_oficial']}")

    # FAQ: preguntas frecuentes (opcional, desde entities.yml)
    faq = entity.get("faq", [])
    if faq:
        lines.append("faq:")
        for item in faq:
            q = str(item.get("q", "")).replace('"', "'")
            a = str(item.get("a", "")).replace('"', "'")
            lines.append(f'  - q: "{q}"')
            lines.append(f'    a: "{a}"')

    # Capa de datos (MuchoTexto Data): se emite solo si la entidad tiene datos_url
    if entity.get("datos_url"):
        lines.append(f"entity_datos_url: {entity['datos_url']}")
        if entity.get("datos_desc"):
            lines.append(f'entity_datos_desc: "{entity["datos_desc"]}"')

    if related_articles:
        lines.append("related_articles:")
        for art in related_articles:
            title_clean = art["title"].replace('"', "'")
            ctx = art.get("context", "")
            ctx = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', ctx)
            ctx = re.sub(r'\*\*([^*]+)\*\*', r'\1', ctx)
            ctx = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', ctx)
            ctx = ctx.replace("**", "").replace("*", "")
            ctx = re.sub(r'\{%.*?%\}', '', ctx)
            ctx = ctx.replace('"', "'").replace(":", ";")[:250]
            lines.append(f'  - title: "{title_clean}"')
            lines.append(f'    url: {art["url"]}')
            if ctx:
                lines.append(f'    context: "{ctx}"')

    laws = entity.get("related_laws", [])
    if laws:
        lines.append("entity_laws:")
        for law in laws:
            lines.append(f'  - "{law}"')

    # Observatory sections, separated by page
    obs_sections = [
        ("glosario", "Glosario", obs_matches.get("glosario", [])),
        ("cronologia", "Cronologia", obs_matches.get("cronologia", [])),
        ("directorio", "Directorio", obs_matches.get("directorio", [])),
        ("regulacion", "Regulacion", obs_matches.get("regulacion", [])),
        ("casos-de-uso", "Casos de uso", obs_matches.get("casos-de-uso", [])),
    ]
    for slug_key, label, entries in obs_sections:
        if entries:
            key = f"obs_{slug_key}"
            lines.append(f"{key}:")
            for entry in entries[:8]:
                e_label = entry.get("label", entry.get("term", "")).replace('"', "'")
                e_ctx = entry.get("context", "")
                e_ctx = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', e_ctx)
                if len(e_ctx) > 200:
                    cut = e_ctx.rfind(' ', 0, 200)
                    e_ctx = e_ctx[:cut] + "..." if cut > 0 else e_ctx[:200] + "..."
                e_ctx = e_ctx.replace('"', "'")
                lines.append(f'  - label: "{e_label}"')
                lines.append(f'    url: {entry["url"]}')
                lines.append(f'    context: "{e_ctx}"')

    lines.append("---")
    lines.append("")
    if related_articles:
        lines.append(f"{len(related_articles)} articulos en el observatorio mencionan a {name}.")
        lines.append("")

    return '\n'.join(lines)


def load_entities():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def article_entity_index(entity_articles, entities):
    """URL del articulo -> entidades que lo mencionan, ordenadas por nombre."""
    names = {e["slug"]: e.get("name", e["slug"]) for e in entities}
    index = {}
    for slug, articles in entity_articles.items():
        for article in articles:
            url = article.get("url")
            if not url:
                continue
            index.setdefault(url, []).append({"slug": slug, "name": names.get(slug, slug)})
    for entries in index.values():
        entries.sort(key=lambda item: item["name"])
    return index


def main():
    entities = load_entities()
    obs_entries = load_observatory_entries()
    os.makedirs(ENTITIES_DIR, exist_ok=True)

    # Remove old entity pages for entities no longer in the list
    valid_slugs = {e["slug"] for e in entities}
    for fname in os.listdir(ENTITIES_DIR):
        if fname == 'index.markdown':
            continue
        slug = fname.replace('.markdown', '')
        if slug not in valid_slugs:
            os.remove(os.path.join(ENTITIES_DIR, fname))
            print(f"  ELIMINADO: {slug}")

    entity_laws = {}
    for entity in entities:
        keys = []
        for law in entity.get("related_laws", []):
            keys.extend(law_keys(law))
        entity_laws[entity["slug"]] = keys

    entity_articles = {}
    generated = 0
    for entity in entities:
        slug = entity["slug"]
        name = entity["name"]
        name_full = entity.get("name_full", name)

        related = []
        for candidate in match_names(name, name_full):
            related = find_mentions_in_posts(candidate)
            if related:
                break
        related = merge_manual_articles(related, entity)

        entity_articles[slug] = related

        obs_matches = match_entity_in_observatory(name, obs_entries)

        content = generate_entity_page(entity, related, obs_matches)
        fpath = os.path.join(ENTITIES_DIR, f"{slug}.markdown")
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(content)

        g_count = len(obs_matches.get("glosario", []))
        c_count = len(obs_matches.get("cronologia", []))
        d_count = len(obs_matches.get("directorio", []))
        r_count = len(obs_matches.get("regulacion", []))
        cu_count = len(obs_matches.get("casos-de-uso", []))
        print(f"  {slug:25s}  {len(related):3d} arts  g:{g_count} c:{c_count} d:{d_count} r:{r_count} cu:{cu_count}")

        generated += 1

    print(f"\n{generated} entity pages generated in entidades/")

    index = article_entity_index(entity_articles, entities)
    index_path = os.path.join(REPO_DIR, "_data", "entidades_por_articulo.yml")
    with open(index_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(index, f, allow_unicode=True, sort_keys=True)
    print(f"entidades_por_articulo.yml: {len(index)} articulos con entidades")

    graph = compute_graph(entities, entity_articles, entity_laws)
    node_slugs = {n["slug"] for n in graph["nodes"]}
    assert len(graph["nodes"]) == len(entities), "grafo: node count mismatch"
    for e in graph["edges"]:
        assert e["source"] in node_slugs and e["target"] in node_slugs, f"grafo: bad edge {e}"
    assert len(graph["edges"]) >= 1, "grafo: no edges computed"

    graph_path = os.path.join(REPO_DIR, "grafo.json")
    with open(graph_path, "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)

    n_ley = sum(1 for e in graph["edges"] if e["type"] == "ley")
    n_art = sum(1 for e in graph["edges"] if e["type"] == "articulo")
    print(f"grafo.json: {len(graph['nodes'])} nodos, {len(graph['edges'])} aristas "
          f"({n_ley} leyes, {n_art} articulos)")

    return 0


if __name__ == "__main__":
    exit(main())
