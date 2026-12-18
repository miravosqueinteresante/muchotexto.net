#!/usr/bin/env python3
"""
build_derived.py — motor unico para las superficies derivadas del observatorio.

Cuatro superficies comparten el mismo patron: un seed curado en
`_data/<nombre>-seed.yml` + lo que los articulos declaran en su front matter
-> `_data/<nombre>.yml`, que las paginas consumen via `site.data.<nombre>`.

    cronologia  <- front matter `hitos`       (seccion por anio)
    glosario    <- front matter `glosario`    (seccion = tema)
    casos       <- front matter `casos`       (seccion = tema)
    directorio  <- front matter `directorio`  (seccion = seccion)

Ademas genera la lista de articulos de `llms.txt` (entre los marcadores
`<!-- ARTICULOS:INICIO/FIN -->`) a partir del front matter `pilar` de cada
post, agrupada por pilar y ordenada por fecha.

Fallback-safe: si una superficie falla, conserva su snapshot y sale 0.

Uso:
    python scripts/build_derived.py              # todas
    python scripts/build_derived.py glosario     # una
"""

import glob
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

from common import read

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, "_data")
POSTS = os.path.join(REPO, "_posts")

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


# ── helpers ──────────────────────────────────────────────────────────────
def norm(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode("ascii").lower().strip()


def parse_front_matter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    return m.group(1) if m else ""


def slug_to_url(path):
    base = os.path.basename(path)[:-3]
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})-(.+)$", base)
    if not m:
        return None
    y, mo, d, slug = m.groups()
    return f"/articulos/{y}/{mo}/{d}/{slug}/"


def article_url(data, path):
    """El permalink del front matter manda; si no existe, cae al filename."""
    permalink = str(data.get("permalink", "") or "").strip()
    if permalink:
        return permalink if permalink.endswith("/") else permalink + "/"
    return slug_to_url(path)


def fmt_fecha(iso):
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
        return f"{d.day} {MESES[d.month - 1].capitalize()} {d.year}"
    except ValueError:
        return iso


def seccion_por_anio(year):
    if year <= 2009:
        return "1973 — 2009"
    if year <= 2019:
        return "2010 — 2019"
    if year <= 2023:
        return "2020 — 2023"
    if year == 2024:
        return "2024"
    if year == 2025:
        return "2025"
    return "2026"


# ── transforms: item del front matter -> (seccion, item) ─────────────────
def _hito(it, ctx):
    fecha = str(it.get("fecha", "")).strip()
    texto = str(it.get("texto", "")).strip()
    if not fecha or not texto:
        return None
    extra = f" [Leer análisis]({ctx['url']})" if ctx["url"] else ""
    if it.get("futuro"):
        orden = fecha if re.match(r"\d{4}", fecha) else "9999"
        return "Lo que viene", {"orden": orden, "fecha": fmt_fecha(fecha), "texto": texto + extra}
    year = int(fecha[:4]) if re.match(r"\d{4}", fecha) else 9999
    return seccion_por_anio(year), {"orden": fecha, "fecha": fmt_fecha(fecha), "texto": texto + extra}


def _glosario(it, ctx):
    termino = str(it.get("termino", "")).strip()
    defin = str(it.get("definicion", "")).strip()
    if not termino or not defin:
        return None
    tema = str(it.get("tema", "Del observatorio")).strip() or "Del observatorio"
    item = {"termino": termino, "definicion": defin}
    if it.get("link"):
        item["link"] = str(it["link"]).strip()
        item["link_text"] = str(it.get("link_text", "")).strip()
    return tema, item


def _caso(it, ctx):
    texto = str(it.get("texto", "")).strip()
    if not texto:
        return None
    tema = str(it.get("tema", "Del observatorio")).strip() or "Del observatorio"
    item = {"titulo": str(it.get("titulo", "") or ctx["title"]).strip(), "texto": texto}
    if ctx["url"]:
        item["url"] = ctx["url"]
    return tema, item


def _directorio(it, ctx):
    nombre = str(it.get("nombre", "")).strip()
    desc = str(it.get("descripcion", "")).strip()
    if not nombre or not desc:
        return None
    seccion = str(it.get("seccion", "Otros")).strip() or "Otros"
    item = {"nombre": nombre, "descripcion": desc}
    if it.get("url"):
        item["url"] = str(it["url"]).strip()
    return seccion, item


# ── configuracion por superficie ─────────────────────────────────────────
SURFACES = {
    "cronologia": {
        "seed": "cronologia-seed.yml", "out": "cronologia.yml",
        "section_key": "seccion", "item_key": "items", "article_field": "hitos",
        "transform": _hito, "dedup": None,
        "sort": lambda it: str(it.get("orden") or "9999"),
        "page": "cronologia.markdown",
    },
    "glosario": {
        "seed": "glosario-seed.yml", "out": "glosario.yml",
        "section_key": "tema", "item_key": "terminos", "article_field": "glosario",
        "transform": _glosario,
        "dedup": lambda s, it: (s, norm(it.get("termino", ""))),
        "sort": None,
        "page": "glosario.markdown",
    },
    "casos": {
        "seed": "casos-seed.yml", "out": "casos.yml",
        "section_key": "tema", "item_key": "casos", "article_field": "casos",
        "transform": _caso,
        "dedup": lambda s, it: (s, norm(it.get("titulo", ""))),
        "sort": None,
        "page": "casos-de-uso.markdown",
    },
    "directorio": {
        "seed": "directorio-seed.yml", "out": "directorio.yml",
        "section_key": "seccion", "item_key": "items", "article_field": "directorio",
        "transform": _directorio,
        "dedup": lambda s, it: (s, norm(it.get("nombre", ""))),
        "sort": None,
        "page": "directorio.markdown",
    },
}


def iter_article_items(cfg):
    """Genera (seccion, item) desde el front matter de los articulos."""
    import yaml
    field = cfg["article_field"]
    for path in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        fm = parse_front_matter(read(path))
        if not fm:
            continue
        try:
            data = yaml.safe_load(fm) or {}
        except Exception:
            continue
        items = data.get(field)
        if not items:
            continue
        ctx = {"url": slug_to_url(path), "title": str(data.get("title", "")).strip()}
        for it in items:
            if not isinstance(it, dict):
                continue
            res = cfg["transform"](it, ctx)
            if res:
                yield res


def touch_page_date(page: str, date_str: str) -> bool:
    """Actualiza last_modified_at de una página derivada si cambió su data."""
    path = os.path.join(REPO, page)
    text = read(path)
    if not text:
        return False
    new = re.sub(
        r"^last_modified_at:\s*.*$",
        f"last_modified_at: {date_str}",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    if new == text:
        return False
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    return True


def build_surface(name, yaml, out_dir=DATA, touch_page=None):
    if touch_page is None:
        touch_page = os.path.abspath(out_dir) == os.path.abspath(DATA)
    cfg = SURFACES[name]
    seed = yaml.safe_load(read(os.path.join(DATA, cfg["seed"]))) or []
    sec = cfg["section_key"]
    ikey = cfg["item_key"]

    groups = {g[sec]: dict(g) for g in seed}
    order = [g[sec] for g in seed]
    existing = set()
    if cfg["dedup"]:
        for s, g in groups.items():
            for it in (g.get(ikey) or []):
                existing.add(cfg["dedup"](s, it))

    for section, item in iter_article_items(cfg):
        if section not in groups:
            groups[section] = {sec: section, ikey: []}
            order.append(section)
        key = cfg["dedup"](section, item) if cfg["dedup"] else None
        if key is not None and key in existing:
            continue
        groups[section].setdefault(ikey, []).append(item)
        if key is not None:
            existing.add(key)

    out = []
    for s in order:
        g = groups[s]
        entry = {sec: s}
        if g.get("intro"):
            entry["intro"] = g["intro"]
        if g.get("nota"):
            entry["nota"] = g["nota"]
        items = g.get(ikey) or []
        if cfg["sort"]:
            items = sorted(items, key=cfg["sort"])
        entry[ikey] = items
        out.append(entry)

    out_path = os.path.join(out_dir, cfg["out"])
    new_bytes = yaml.safe_dump(
        out, allow_unicode=True, sort_keys=False, default_flow_style=False
    ).encode("utf-8")
    if os.path.exists(out_path):
        with open(out_path, "rb") as f:
            old_bytes = f.read()
    else:
        old_bytes = b""
    old_text = old_bytes.decode("utf-8").lstrip("\ufeff").replace("\r\n", "\n")
    new_text = new_bytes.decode("utf-8")
    if old_text != new_text:
        with open(out_path, "wb") as f:
            f.write(new_bytes)
        page = cfg.get("page")
        if page and touch_page:
            today = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y-%m-%d")
            touch_page_date(page, today)
    n = sum(len(g[ikey]) for g in out)
    return len(out), n


# ── llms.txt: lista de articulos derivada del front matter `pilar` ────────
# Se regenera entre dos marcadores HTML; el resto del archivo es curado a mano.
SITE_URL = "https://muchotexto.net"

PILARES = {
    1: "Infraestructura y energía",
    2: "Geopolítica y regulación tech",
    3: "IA, sociedad y trabajo",
    4: "Tecnología aplicada + ecosistema",
    5: "Cultura, filosofía y futuro",
}

MARK_INI = "<!-- ARTICULOS:INICIO -->"
MARK_FIN = "<!-- ARTICULOS:FIN -->"


def iter_pilar_articles(yaml):
    """Genera (pilar, slug, title, description, url) de los posts con `pilar`."""
    for path in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        fm = parse_front_matter(read(path))
        if not fm:
            continue
        try:
            data = yaml.safe_load(fm) or {}
        except Exception:
            continue
        pilar = data.get("pilar")
        url = article_url(data, path)
        title = str(data.get("title", "")).strip()
        if not isinstance(pilar, int) or pilar not in PILARES or not url or not title:
            continue
        yield pilar, os.path.basename(path)[:-3], title, str(data.get("resumen", "")).strip(), url


def build_llms(yaml):
    grupos = {n: [] for n in PILARES}
    for pilar, slug, title, desc, url in iter_pilar_articles(yaml):
        grupos[pilar].append(f"- [{title}]({SITE_URL}{url})")

    body = []
    for n in sorted(PILARES):
        body.append(f"### Pilar {n}: {PILARES[n]}")
        body.extend(grupos[n])
        body.append("")
    return "\n".join(body).rstrip()


PILLAR_MARK_INI = "<!-- PILAR:{n}:INICIO -->"
PILLAR_MARK_FIN = "<!-- PILAR:{n}:FIN -->"


def build_pillar_section(n, yaml):
    entries = []
    for pilar, slug, title, desc, url in iter_pilar_articles(yaml):
        if pilar != n:
            continue
        entry = f"- **[{title}]({{% post_url {slug} %}})**"
        if desc:
            entry += f" — {desc}"
        entries.append(entry)
    return "\n".join(entries)


def write_pillar(yaml):
    path = os.path.join(REPO, "ia-en-paraguay.markdown")
    txt = read(path)
    total = 0
    for n in sorted(PILARES):
        ini = txt.find(PILLAR_MARK_INI.format(n=n))
        fin = txt.find(PILLAR_MARK_FIN.format(n=n))
        if ini == -1 or fin == -1 or fin <= ini:
            print(f"WARN: pilar {n} sin marcadores; no se toca.")
            continue
        body = build_pillar_section(n, yaml)
        txt = txt[:ini + len(PILLAR_MARK_INI.format(n=n))] + "\n\n" + body + "\n\n" + txt[fin:]
        total += body.count("- **")
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
    return total


def write_llms(body):
    path = os.path.join(REPO, "llms.txt")
    txt = read(path)
    ini = txt.find(MARK_INI)
    fin = txt.find(MARK_FIN)
    if ini == -1 or fin == -1 or fin <= ini:
        print("WARN: llms.txt sin marcadores de articulos; no se toca.")
        return 0
    new = txt[:ini + len(MARK_INI)] + "\n\n" + body + "\n\n" + txt[fin:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    return body.count("\n- [")


ENT_MARK_INI = "<!-- ENTIDADES:INICIO -->"
ENT_MARK_FIN = "<!-- ENTIDADES:FIN -->"
ENT_MAX_LINE = 160


def build_llms_entities(entities):
    """Una linea por entidad: nombre, URL de su ficha y descripcion recortada."""
    lines = []
    for ent in entities or []:
        slug = str(ent.get("slug", "")).strip()
        name = str(ent.get("name", "")).strip()
        if not slug or not name:
            continue
        prefix = f"- [{name}]({SITE_URL}/entidades/{slug}/)"
        desc = re.sub(r"\s+", " ", str(ent.get("description", ""))).strip()
        room = ENT_MAX_LINE - len(prefix) - 2  # ": "
        if room > 0 and len(desc) > room:
            cut = desc.rfind(" ", 0, room)
            desc = desc[:cut] if cut > 0 else desc[:room]
        lines.append(prefix + (f": {desc}" if desc else ""))
    return "\n".join(lines)


def write_llms_entities(entities):
    path = os.path.join(REPO, "llms.txt")
    txt = read(path)
    ini = txt.find(ENT_MARK_INI)
    fin = txt.find(ENT_MARK_FIN)
    if ini == -1 or fin == -1 or fin <= ini:
        print("WARN: llms.txt sin marcadores de entidades; no se toca.")
        return 0
    body = build_llms_entities(entities)
    new = txt[:ini + len(ENT_MARK_INI)] + "\n\n" + body + "\n\n" + txt[fin:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(new)
    return len(body.splitlines()) if body else 0


def main():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        import yaml
    except ImportError:
        print("WARN: PyYAML no disponible; se conservan los snapshots.")
        return 0

    names = [a for a in sys.argv[1:] if a in SURFACES] or list(SURFACES)
    for name in names:
        try:
            secs, items = build_surface(name, yaml)
            print(f"OK: _data/{SURFACES[name]['out']} = {secs} secciones, {items} items.")
        except Exception as e:
            print(f"WARN: no se pudo generar '{name}' ({e}); se conserva el snapshot.")
    try:
        n = write_llms(build_llms(yaml))
        print(f"OK: llms.txt = {n} articulos enlazados.")
    except Exception as e:
        print(f"WARN: no se pudo generar llms.txt ({e}); se conserva.")
    try:
        entities = yaml.safe_load(read(os.path.join(REPO, "_data", "entities.yml"))) or []
        n = write_llms_entities(entities)
        print(f"OK: llms.txt = {n} entidades enlazadas.")
    except Exception as e:
        print(f"WARN: no se pudo generar entidades de llms.txt ({e}); se conserva.")
    try:
        n = write_pillar(yaml)
        print(f"OK: ia-en-paraguay.markdown = {n} articulos enlazados.")
    except Exception as e:
        print(f"WARN: no se pudo generar ia-en-paraguay.markdown ({e}); se conserva.")
    return 0


if __name__ == "__main__":
    sys.exit(main())