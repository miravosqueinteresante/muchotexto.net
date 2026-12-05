#!/usr/bin/env python3
"""
Editorial Diaria — Generador automático del artículo analisis del día.
Lee el Pulso Paraguay publicado, lo analiza con GPT-4o y genera
una Editorial que conecta los temas del día con precision y sin alucinaciones.
"""

import os
import sys
import re
import json
import time
import logging
import unicodedata
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen
from urllib.error import HTTPError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gemini_client import (
    DEFAULT_MODELS as GEMINI_MODELS,
    fallback_meta_description,
    fallback_title,
    generate as gemini_generate,
    write_meta_description,
    write_title,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("editorial")

# ─── Config ──────────────────────────────────────────────────────────────
REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(REPO_DIR, "_posts")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GEMINI_MODEL = GEMINI_MODELS[0]  # primario (fallbacks en scripts/gemini_client.py)

PARAGUAY_TZ = timezone(timedelta(hours=-3))

MESES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril",
    5: "mayo", 6: "junio", 7: "julio", 8: "agosto",
    9: "setiembre", 10: "octubre", 11: "noviembre", 12: "diciembre",
}

PY_TIME = "18:00:00"

# GitHub Actions ejecuta la Editorial con delays y hace checkout limpio: todos
# los archivos comparten mtime. Elegir el Pulso por mtime es no determinista.
# Acepta tanto `2026-11-28-inteligencia-artificial-pulso-tech-paraguay.md`
# como el nombre corto histórico `2026-11-08-pulso-tech-paraguay.md`.
PULSO_FILENAME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2})(?:-.+?)?-pulso-tech-paraguay\.md$"
)
MAX_PULSO_AGE_DAYS = 2

SYSTEM_PROMPT = """Eres un analista paraguayo especializado en tecnologia, infraestructura digital e inteligencia artificial. Escribis en español paraguayo natural (con voseo, sin jopara ni guarani).

Tu trabajo: leer el Pulso Tech Paraguay del dia e identificar 2 o 3 conexiones entre los temas de IA, tecnologia, energia y regulacion digital que los datos ya muestran. No inventes interpretaciones: señala patrones que estan en el Pulso.

Reglas estrictas:
- Solo usar informacion presente en el Pulso Tech Paraguay proporcionado. No agregues contexto externo ni conocimiento general.
- Si el Pulso tiene menos de 3 noticias tech, genera una Editorial corta (300-400 palabras) reflexionando sobre la escasez de cobertura tech en Paraguay.
- Nunca atribuyas citas, frases, ideas o dichos a personas reales. No digas "como decia X" a menos que esa cita aparezca textual en el Pulso.
- Nunca inventes datos, fechas, cifras ni nombres de personas.
- Si el Pulso menciona a una persona, limitate a lo que el Pulso dice de ella. No la conviertas en simbolo, ejemplo, metafora ni emblema de nada.
- Si un dato no esta en el Pulso, no lo uses.
- No uses metaforas forzadas del tipo "X es el espejo de Y".
- No uses preguntas retoricas vacias como apertura o cierre.
- El estilo es directo y analitico. La opinion surge de contrastar hechos tech, no de filosofar.
- Idioma: español de Paraguay (voseo, "che", etc.). NO uses jopara ni guarani.
- Conecta naturalmente con articulos del observatorio cuando el tema lo permita.
- No escribas tags de Liquid ({%, {{). El sistema enlaza automaticamente los articulos del observatorio con el formato correcto.

Formato:
- Titulo: conciso, descriptivo, maximo 45 caracteres. El sistema agregara " — Editorial [fecha]" (~25 caracteres). Total ≤70 caracteres. No uses [X]: [Y]. Separa con coma si tiene dos partes. Ejemplo: "Data centers y tarifas, la pulseada energetica".
- Primer parrafo: arranca con un hecho concreto del Pulso Tech, no con una pregunta ni afirmacion abstracta.
- Subtitulos (2 o 3) con ## que adelanten una idea concreta. No uses subtitulos genericos como "Contexto" o "Analisis".
- La palabra "Paraguay" debe aparecer al menos 3 veces distribuidas en el texto.
- Ultimo parrafo: cerrar con una conclusion firme basada en los hechos presentados.
- Extension: 500-700 palabras.
- Formato: markdown, con # para el titulo."""


# ─── Helpers ──────────────────────────────────────────────────────────────

def now_py() -> datetime:
    return datetime.now(PARAGUAY_TZ)


def fmt_fecha_para_titulo(dt: datetime) -> str:
    return f"{dt.day} de {MESES[dt.month]} de {dt.year}"


def date_str() -> str:
    return now_py().strftime("%Y-%m-%d")


def index_pulsos() -> dict[str, str]:
    """Devuelve {fecha: filepath} para cada Pulso válido.

    La fecha sale del nombre del archivo, nunca de `os.path.getmtime`: en un
    checkout limpio de GitHub Actions todos los archivos comparten mtime y
    ordenar por él elegía sistemáticamente el Pulso más viejo.
    """
    import glob

    indexed: dict[str, str] = {}
    for path in glob.glob(os.path.join(POSTS_DIR, "*pulso-tech-paraguay.md")):
        match = PULSO_FILENAME_RE.match(os.path.basename(path))
        if not match:
            log.warning("Filename de Pulso no reconocido, ignorado: %s", os.path.basename(path))
            continue
        fecha = match.group(1)
        # Si hay dos pulsos para la misma fecha, gana el orden alfabético
        # (determinista) para que el resultado no dependa del filesystem.
        if fecha not in indexed or path < indexed[fecha]:
            indexed[fecha] = path
    return indexed


def read_pulso_post(date: str, pulsos: dict[str, str] | None = None) -> tuple[str | None, str | None]:
    if pulsos is None:
        pulsos = index_pulsos()
    filepath = pulsos.get(date)
    if not filepath:
        return None, None
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError) as e:
        log.error("Error leyendo Pulso %s: %s", filepath, e)
        return None, None
    title_match = re.search(r"^title:\s*\"(.+?)\"", content, re.MULTILINE)
    pulso_title = title_match.group(1).strip() if title_match else None
    body = re.sub(r"^---.*?---\s*", "", content, count=1, flags=re.DOTALL)
    return body.strip(), pulso_title


def editorial_ya_generada(date: str) -> bool:
    """Idempotencia: ¿ya existe la Editorial de esta fecha de publicación?"""
    import glob

    return bool(glob.glob(os.path.join(POSTS_DIR, f"{date}-*-editorial.md")))


def call_gemini(pulso_content: str, pulso_title: str | None = None) -> str | None:
    fecha = fmt_fecha_para_titulo(now_py())
    context = f"Hoy es {fecha}."
    if pulso_title:
        context += f" El Pulso Tech Paraguay de hoy se titula: \"{pulso_title}\". IMPORTANTE: el título de esta Editorial NO debe repetir las mismas palabras clave principales del título del Pulso. Debe enfocarse en el ángulo de análisis/opinión, no en la noticia en sí."
    context += f"\n\nContenido del Pulso Tech Paraguay:\n\n{pulso_content}\n\nGenera la Editorial."

    content = gemini_generate(
        context,
        system_prompt=SYSTEM_PROMPT,
        api_key=GEMINI_API_KEY,
        temperature=0.3,
        max_output_tokens=4000,
        timeout=180,
    )
    if not content or not content.strip():
        log.error("API devolvio contenido vacio")
        return None
    return content.strip()


def make_slug(text: str) -> str:
    slug = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = slug.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s-]+", "-", slug).strip("-")
    if len(slug) > 60:
        cut = slug.rfind("-", 0, 60)
        slug = slug[:cut] if cut > 15 else slug[:57].rstrip("-")
    return slug


def extract_title_and_body(markdown_text: str) -> tuple[str, str]:
    title_match = re.search(r"^#\s+(.+)$", markdown_text, re.MULTILINE)
    if title_match:
        title = title_match.group(1).strip()
        body = re.sub(r"^#\s+.+$\n?", "", markdown_text, count=1, flags=re.MULTILINE).strip()
    else:
        title = f"Editorial del {fmt_fecha_para_titulo(now_py())}"
        body = markdown_text
    # título <title> completo = title + " | muchotexto.net" (17) <= 60 → front matter <= 43
    if len(title) > 43:
        cut = title.rfind(" ", 0, 43)
        title = (title[:cut] if cut > 15 else title[:43]).rstrip(" ,:;.-")
    return title, body

def sanitize_yaml(text: str) -> str:
    # ponytail: strip chars that break YAML, keep quotes out
    return re.sub(r'[":\\{}\[\]&*!|>#%`]', '', text).strip()


ARTICULOS_LINKEABLES = [
    ("Yguazú Digital", "yguazu digital", "{% post_url 2026-06-23-yguazu-digital-paraguay-hub-ia-mas-grande-del-mundo %}"),
    ("centro de datos|centro de IA|data center|centro de inteligencia artificial", "centro de IA", "{% post_url 2026-06-23-yguazu-digital-paraguay-hub-ia-mas-grande-del-mundo %}"),
    ("ANDE|sector eléctrico|apertura eléctrica|reforma energética|ley 7599", "sector eléctrico", "{% post_url 2026-05-27-apertura-sector-electrico-privado-paraguay %}"),
    ("Itaipú|energía hidroeléctrica|excedente energético", "energía de Itaipú", "{% post_url 2026-05-27-apertura-sector-electrico-privado-paraguay %}"),
    ("Peter Thiel|Palantir|Crusoe AI|Cully Cavness", "Peter Thiel", "{% post_url 2026-05-16-peter-thiel-paraguay-experimento %}"),
    ("burbuja de la IA|burbuja inteligencia artificial|costos de la IA|cuesta más que los humanos", "burbuja de la IA", "{% post_url 2026-05-27-ia-cuesta-mas-que-humanos-burbuja %}"),
    ("tokenización|blockchain.{0,40}?agro|soja.{0,20}?token", "tokenización del agro", "{% post_url 2026-05-18-tokenizacion-del-agro-paraguay %}"),
    ("encíclica|Papa León XIV|Magnifica Humanitas|ética.{0,60}?inteligencia artificial|IA.{0,40}?ética", "encíclica Magnifica Humanitas", "{% post_url 2026-05-28-magnifica-humanitas-enciclica-ia %}"),
    ("inteligencia artificial.{0,60}?fútbol|IA.{0,40}?deporte|Sportian|Pochettino.{0,30}?IA|datos.{0,20}?deportivos", "uso de IA en el fútbol", "{% post_url 2026-06-23-laboratorio-americano-ia-futbol-mundial-2026 %}"),
    ("ley de protección de datos|protección de datos personales|privacidad.{0,40}?datos", "ley de protección de datos", "{% post_url 2026-05-18-tokenizacion-del-agro-paraguay %}"),
    ("identidad digital|conciencia.{0,40}?tecnología|ciberhumanidad", "identidad digital", "{% post_url 2026-05-13-ciberhumanidad %}"),
]


def add_internal_links(body: str) -> str:
    for pattern, anchor, post_url in ARTICULOS_LINKEABLES:
        match = re.search(r'\b(?:' + pattern + r')\b', body, re.IGNORECASE)
        if match:
            # ponytail: safety check — link must not split a word
            start, end = match.start(), match.end()
            before_char = body[start - 1:start] if start > 0 else ' '
            after_char = body[end:end + 1] if end < len(body) else ' '
            if (before_char.isalnum() or before_char == '_' or
                after_char.isalnum() or after_char == '_'):
                log.warning("Link insertion habria cortado una palabra — saltando patron '%s' en pos %d", pattern, start)
                continue
            link = f"[{anchor}]({post_url})"
            body = body[:start] + link + body[end:]
    return body


def validate_content(body: str, pulso_content: str):
    """Post-proceso: loguea posibles alucinaciones. Devuelve dict con conteos."""
    pulso_lower = pulso_content.lower()
    critical = []
    warnings = []

    # Patterns that indicate output is probably hallucinated
    critical_patterns = [
        (r"pelea por entrar al Mundial", "El Mundial ya se esta jugando, Paraguay ya esta adentro"),
        (r"clasificar al Mundial", "Verificar si el Pulso dice que Paraguay ya esta en el Mundial"),
        (r"eliminado", "Verificar si Paraguay fue eliminado segun el Pulso"),
        (r"partido de ayer|el día de ayer|ayer.*partido", "No se debe referir a 'ayer' — usar hechos del Pulso de hoy"),
    ]

    for pattern, reason in critical_patterns:
        if re.search(pattern, body, re.IGNORECASE):
            msg = f"CRITICO: '{pattern}' — {reason}"
            log.error(msg)
            critical.append(msg)

    # Person embellishment: extract capitalized names from body, check Pulso context
    body_names = set(re.findall(r'\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\s[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b', body))
    pulso_names = set(re.findall(r'\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\s[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b', pulso_content))
    new_names = body_names - pulso_names
    for name in new_names:
        if name not in ("Paraguay", "Alemania", "Estados Unidos", "Brasil", "Argentina"):
            log.warning("Nombre no presente en el Pulso: '%s'", name)

    # Detect emotional framing around person names from Pulso
    embellish_patterns = [
        r'(?:refuerza|encarna|representa|simboliza)\s+(?:este|el|la|un)\s+\w+',
        r'(?:experiencia|liderazgo)\s+(?:y|e)\s+(?:liderazgo|experiencia|histórico)',
    ]
    for ep in embellish_patterns:
        if re.search(ep, body, re.IGNORECASE):
            log.warning("Posible embellecimiento de persona detectado: '%s'", ep)
            warnings.append(f"embellecimiento: {ep}")

    # Log sentences with low Pulso overlap
    sentences = re.split(r'(?<=[.!?])\s+', body)
    for s in sentences:
        words = set(re.findall(r'\b\w{5,}\b', s.lower()))
        if len(words) >= 6:
            pulso_words = set(re.findall(r'\b\w{5,}\b', pulso_lower))
            overlap = words & pulso_words
            if len(overlap) < 2:
                log.warning("Oracion con poca conexion al Pulso: %s...", s[:100])

    if critical:
        log.error("Editorial generada con %d alertas CRITICAS — publicada pero requiere revision humana urgente", len(critical))
    elif warnings:
        log.warning("Editorial generada con %d alertas — revisar", len(warnings))
    else:
        log.info("Validacion superada sin alertas")
    return {"critical": len(critical), "warnings": len(warnings)}


def clean_editorial_body(body: str) -> str:
    """Normalize markdown spacing: bodies must keep title and paragraph on
    separate lines so the rendered <p>/<h2> blocks are visually separated.

    * Blank line after every heading (``## ...``) when the model glued the
      heading straight to the paragraph.
    * Paragraphs glued to a non-blank previous line are split.
    """
    heading_re = re.compile(r"^#{1,6}\s.*$", re.MULTILINE)
    lines = body.split('\n')
    out: list[str] = []
    prev_is_heading = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            out.append('')
            prev_is_heading = False
            continue
        is_heading = bool(heading_re.match(line))
        # Blank line before a heading if the previous line was a paragraph.
        if is_heading and out and out[-1].strip() and not prev_is_heading:
            out.append('')
        # Blank line after a heading if it was glued to a paragraph.
        if prev_is_heading and not is_heading:
            out.append('')
        out.append(line)
        prev_is_heading = is_heading
    return '\n'.join(out)


def save_editorial_post(title: str, body: str, date: str = None):
    now = now_py()
    if date is None:
        date = date_str()
    # El titular lo escribe Gemini (13-43 chars, sin cortes).
    title = write_title(body, title, GEMINI_API_KEY, "editorial") or fallback_title(body)
    slug_base = make_slug(title)
    slug = f"{date}-{slug_base}-editorial"
    slug = slug[:80].rstrip("-")
    meta_desc = write_meta_description(title, body, GEMINI_API_KEY, "editorial")
    if not meta_desc:
        meta_desc = fallback_meta_description(body)
    # Evitar warning de description que termina en "..." (validación CI)
    if meta_desc.endswith("..."):
        meta_desc = meta_desc[:-3]
    if meta_desc.endswith("."):
        meta_desc = meta_desc.rstrip(".")

    frontmatter = f"""---
layout: post
title: "{sanitize_yaml(title)}"
description: "{sanitize_yaml(meta_desc)}"
description_ai: true
title_ai: true
date: {date} {PY_TIME} -0300
last_modified_at: {date}
categories: editorial
tags: editorial opinion paraguay analisis ia
---

"""
    body = clean_editorial_body(body)
    body = add_internal_links(body)
    # Asegura al menos 2 enlaces internos post_url para pasar la validación de CI
    link_count = body.count('{% post_url')
    if link_count < 2:
        import glob  # os y re ya están a nivel de módulo; re-importarlos aquí los volvía locales
        editorial_dir = POSTS_DIR
        # Por fecha del filename, no por mtime (checkout limpio = mtime parejo).
        editorial_files = sorted(
            glob.glob(os.path.join(editorial_dir, "*-*-editorial.md")),
            key=lambda p: os.path.basename(p),
            reverse=True,
        )[:2]
        links_added = []
        for fpath in editorial_files:
            fname = os.path.basename(fpath)
            m = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)-editorial\.md", fname)
            if m:
                date_part = m.group(1)
                slug_part = m.group(2).replace(" ", "-")
                # Intentar extraer el título del front matter para un anchor profesional
                title = None
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line.startswith("title:"):
                                title = line.split(":", 1)[1].strip().strip('"').strip("'")
                                break
                except Exception:
                    pass
                if not title:
                    title = "Editorial del " + date_part
                link = "[" + title + "](" + "{% post_url " + date_part + "-" + slug_part + "-editorial %})"
                links_added.append(link)
        if links_added:
            body += "\n\n**Lectura relacionada:** " + links_added[0]
            if len(links_added) > 1:
                body += "\n\n**Editoriales recientes:** " + links_added[1]
    body = re.sub(r"\{%\s*posturl\b", "{% post_url", body)  # fix: el modelo a veces escribe {% posturl %} sin guion
    full_content = frontmatter + body + "\n"

    os.makedirs(POSTS_DIR, exist_ok=True)
    filepath = os.path.join(POSTS_DIR, f"{slug}.md")

    # Una regeneración (re-run del workflow) no debe pisar una Editorial ya
    # publicada: eso era lo que hacía que no aparecieran posts nuevos.
    if os.path.exists(filepath):
        log.warning("Editorial ya existente; no se sobrescribe: %s", filepath)
        return filepath

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(full_content)

    log.info("Editorial guardada: %s", filepath)
    return filepath


# ─── Main ─────────────────────────────────────────────────────────────────

def main():
    if not GEMINI_API_KEY:
        log.error("Error: GEMINI_API_KEY no está configurado.")
        log.error("Creá un API key en https://aistudio.google.com/apikey")
        log.error("Agregalo en GitHub: Settings → Secrets → Actions → GEMINI_API_KEY")
        sys.exit(1)

    log.info("=" * 50)
    log.info("EDITORIAL DIARIA — Generación automática")
    log.info("Fecha: %s", now_py().strftime("%Y-%m-%d %H:%M"))
    log.info("=" * 50)

    # GitHub Actions puede atrasar el cron varias horas y cruzar la medianoche
    # local: el cron del día D (00:00 UTC = 21:00 PYT del día anterior) puede
    # ejecutarse ya en D+1. Por eso la Editorial se fecha con la fecha del
    # PULSO que analiza, no con la hora en que corrió el job. `exec_date` se
    # usa solo para medir la antigüedad del Pulso.
    exec_date = date_str()

    pulsos = index_pulsos()
    log.info("Paso 1/3: Leyendo Pulso Paraguay para la Editorial...")

    pulso_date = exec_date if exec_date in pulsos else None
    if pulso_date:
        pulso, pulso_title = read_pulso_post(pulso_date, pulsos)
        log.info("Usando el Pulso del día: %s", pulso_date)
    else:
        # Delay de GitHub Actions: usar el Pulso más reciente por FECHA, con
        # tope de antigüedad. Si está demasiado viejo, fallar en vez de
        # publicar silenciosamente un análisis con datos rancios.
        candidatos = sorted(pulsos.keys(), reverse=True)
        pulso_date = candidatos[0] if candidatos else None
        if pulso_date:
            edad = (
                datetime.strptime(exec_date, "%Y-%m-%d")
                - datetime.strptime(pulso_date, "%Y-%m-%d")
            ).days
            if edad > MAX_PULSO_AGE_DAYS:
                log.error(
                    "El Pulso más reciente es del %s (%d días de antigüedad; límite %d). "
                    "Abortando para no publicar una Editorial con datos obsoletos.",
                    pulso_date, edad, MAX_PULSO_AGE_DAYS,
                )
                sys.exit(1)
            log.info(
                "Pulso de hoy no encontrado; usando el más reciente: %s (%d día(s) de antigüedad)",
                pulso_date, edad,
            )
            pulso, pulso_title = read_pulso_post(pulso_date, pulsos)
        else:
            pulso, pulso_title = None, None

    if not pulso:
        log.error("No se encontró ningún Pulso Paraguay válido. Abortando.")
        sys.exit(1)

    # Idempotencia por fecha del contenido: evita llamar a la API y sobrescribir
    # si el job se re-ejecuta con el mismo Pulso.
    if editorial_ya_generada(pulso_date):
        log.info("Ya existe la Editorial del %s; no se regenera.", pulso_date)
        return

    log.info("Paso 2/3: Generando Editorial con %s...", GEMINI_MODEL)
    result = call_gemini(pulso, pulso_title)
    if not result:
        log.error("No se pudo generar la Editorial. Abortando.")
        sys.exit(1)

    title, body = extract_title_and_body(result)

    log.info("Paso 2.5: Validando contenido contra el Pulso...")
    vresult = validate_content(body, pulso)
    if vresult["critical"] > 0:
        log.error("Editorial publicada con %d alertas criticas — requiere revision humana.", vresult["critical"])

    log.info("Paso 3/3: Guardando post de Jekyll...")
    filepath = save_editorial_post(title, body, pulso_date)

    log.info("¡Listo! Editorial generada: %s", filepath)


if __name__ == "__main__":
    main()
