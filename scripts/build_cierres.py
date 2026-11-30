#!/usr/bin/env python3
"""Genera el manifiesto de cierre long-form `_data/cierres.yml`.

No inventa artefactos: clasifica lo que existe en el entorno local.
- completo: research_<topic>/ con plan, findings, gap y spotcheck.
- parcial: carpeta identificable con artefactos incompletos.
- legacy: sin carpeta o carpeta vacía; requiere cierre resumido antes de reeditar.

Uso: python scripts/build_cierres.py [--check]

Solo local: sin carpetas research_* no escribe ni pretende validar; en un
checkout limpio responde con un aviso y sale con error.
"""

import argparse
import os
import re
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
POSTS = REPO / "_posts"
OUT = REPO / "_data" / "cierres.yml"
NON_ANALYSIS = {
    "2026-05-10-primer-articulo",
    "2026-06-10-que-es-realmente-el-futbol",
}

# Alias históricos: el artículo usa un slug distinto al directorio de research.
ALIASES = {
    "tokenizacion-del-agro-paraguay": "research_tokenizacion_agro",
    "cinco-tecnologias-que-prometieron-cambiar-todo": "research_cinco_tech",
    "peter-thiel-paraguay-experimento": "research_peter_thiel",
    "magnifica-humanitas-enciclica-ia": "research_magnifica_humanitas",
    "laboratorio-americano-ia-futbol-mundial-2026": "research_futbol",
    "yguazu-digital-paraguay-hub-ia-mas-grande-del-mundo": "research_yguazu_digital",
    "anotacion-datos-paraguay-hub-trabajo-digital-ia": "research_anotacion_datos",
    "ley-proteccion-datos-paraguay-ia": "research_ley_proteccion_datos",
    "educacion-tech-paraguay-ia": "research_educacion_tech",
    "paraguay-china-taiwan-geopolitica-ia": "research_china_taiwan",
    "fintech-paraguay-ecosistema": "research_fintech",
    "talento-tech-paraguay-ia": "research_talento_tech",
    "agro-40-paraguay-ia": "research_agro_40",
    "semiconductores-taiwan-paraguay": "research_semiconductor",
    "startups-ia-paraguay": "research_startups_ia",
    "starlink-paraguay-conectividad": "research_starlink",
    "smart-cities-asuncion-paraguay": "research_asuncion",
    "ia-justicia-paraguay": "research_ia-justicia",
    "ecommerce-logistica-paraguay": "research_ecommerce",
    "guarani-ia": "research_guarani",
    "modelo-itaipu-gobernanza-ia": "research_itaipu",
    "energia-renovable-cambio-climatico-paraguay": "research_energia_renovable",
    "mesa-energetica-pen-2050-paraguay": "research_mesa-energetica-pen-2050",
    "ente-regulador-energia": "research_ente-regulador",
    "modelo-institucional-psr-sector-electrico": "research_modelo-institucional-psr",
    "estudio-ceare-tarifa-paraguay": "research_estudio-ceare",
    "energia-nuclear-paraguay-eeuu": "research_nuclear",
    "paraguay-investor-pass-residencia-inversores": "research_investor_pass",
    "cervepar-ia-algoritmo-vende-humano-decide": "research_cervepar",
    "apertura-sector-electrico-privado-paraguay": "research_apertura_electrica",
    "ia-cuesta-mas-que-humanos-burbuja": "research_ai_bubble",
    "de-la-soja-al-silicio-matriz-exportadora-paraguay": "research_soja_silicio",
    "gobierno-digital-paraguay": "research_gov_digital",
    "ia-periodismo-paraguay": "research_ai_journalism_2026",
    "ia-salud-paraguay": "research_ai_health_latam",
    "ciberseguridad-paraguay": "research_paraguay_cyber",
    "ia-corrupcion-paraguay": "research_ai_corruption",
    "ministerio-energia-mineria-hidrocarburos": "research_ministerio-mmeh",
    "los-contratos-secretos-de-ande": "research_contratos_ande",
    "araico-supercomputadora-yguazu-paraguay": "research_araico",
    "atome-ande-salida-paraguay": "research_atome",
    "brecha-triple-jovenes-paraguayos": "research_brecha-triple",
    "5g-segunda-subasta-paraguay": "research_5g",
    "silicon-valley-cono-sur-paraguay": "research_silicon_valley",
}

REQUIRED = ("research_plan.md", "gap_report.md", "spotcheck.md")

# Juicio editorial que no se deduce de la presencia de archivos: se cura aquí
# para que la regeneración no lo pierda ni lo convierta en un falso "completo".
CURATED_MOTIVOS = {
    "cinco-tecnologias-que-prometieron-cambiar-todo": (
        "Auditoria parcial: 3 claims de Meta verificados (2 PARTIALLY TRUE). "
        "Resto de claims (NFTs, Hyperloop, Google Glass, Segway) pendiente de verificacion completa."
    ),
    "gobierno-digital-paraguay": (
        "Cierre resumido para corrección del identificador de la Ley 6822 contra "
        "Digesto Legislativo, MEF y SILPY; alcance limitado a ese dato."
    ),
}
CURATED_PARTIAL = {
    "cinco-tecnologias-que-prometieron-cambiar-todo",
}


def post_data(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}


def analysis_posts(repo: Path = REPO):
    for path in sorted((repo / "_posts").glob("*.md")):
        data = post_data(path)
        categories = data.get("categories") or []
        if isinstance(categories, str):
            categories = [categories]
        if (
            "articulos" in categories
            and data.get("pilar")
            and path.stem not in NON_ANALYSIS
        ):
            yield path, data


def missing_artifacts(directory):
    if not directory.is_dir():
        return list(REQUIRED) + ["findings_*.md"]
    missing = [name for name in REQUIRED if not (directory / name).exists()]
    if not list(directory.glob("findings_*.md")):
        missing.append("findings_*.md")
    return missing


def classify(path: Path, data: dict, repo: Path = REPO) -> dict:
    topic = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    exact = repo / ("research_" + topic)
    aliased = ALIASES.get(topic)
    candidates = []
    if exact.is_dir():
        candidates.append(exact)
    if aliased and (repo / aliased).is_dir() and (repo / aliased) not in candidates:
        candidates.append(repo / aliased)
    directory = min(candidates, key=lambda d: (len(missing_artifacts(d)), 0 if d == exact else 1)) if candidates else None

    missing = missing_artifacts(directory) if directory else list(REQUIRED) + ["findings_*.md"]
    curated = CURATED_MOTIVOS.get(topic)
    if directory and not missing:
        status = "parcial" if topic in CURATED_PARTIAL else "completo"
        motivo = curated or (
            "Cierre parcial declarado por el editor; pendiente fuera del expediente local."
            if status == "parcial" else None
        )
    elif directory and directory.is_dir() and any(directory.iterdir()):
        status = "parcial"
        motivo = curated or "Carpeta identificable con artefactos incompletos; backfill pendiente."
    else:
        status = "legacy"
        motivo = curated or "Sin carpeta de investigación identificable o carpeta vacía; exige cierre resumido antes de una nueva edición."
        directory = None

    return {
        "slug": path.stem,
        "research_dir": str(directory.relative_to(repo)).replace("\\", "/") if directory else None,
        "estado": status,
        "faltantes": missing if status != "completo" else [],
        "motivo": motivo,
        "last_modified_at": data.get("last_modified_at"),
    }


def build_manifest(repo: Path = REPO) -> list[dict]:
    return [classify(path, data, repo) for path, data in analysis_posts(repo)]


def manifest_diff(manifest_data: dict, entries: list[dict]) -> list[str]:
    """Devuelve diferencias legibles entre el manifiesto y los artefactos locales."""
    current = {entry["slug"]: entry for entry in (manifest_data or {}).get("cierres", [])}
    expected = {entry["slug"]: entry for entry in entries}
    diffs = []
    for slug in sorted(set(current) - set(expected)):
        diffs.append(f"{slug}: entrada sobrante en el manifiesto")
    for slug in sorted(set(expected) - set(current)):
        diffs.append(f"{slug}: entrada faltante en el manifiesto")
    for slug in sorted(set(current) & set(expected)):
        for field in ("estado", "research_dir", "faltantes", "motivo"):
            a = current[slug].get(field)
            b = expected[slug].get(field)
            if field in ("research_dir", "motivo"):
                a, b = a or "", b or ""
            elif field == "faltantes":
                a, b = a or [], b or []
            if a != b:
                diffs.append(f"{slug}: {field} desactualizado ({a!r} -> {b!r})")
    return diffs


def has_local_artifacts(repo: Path | None = None) -> bool:
    return any((repo or REPO).glob("research_*"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="no escribe; falla si el manifiesto no coincide con los artefactos locales",
    )
    args = parser.parse_args(argv)

    if not has_local_artifacts():
        print("ERROR: sin artefactos research_* en este checkout; build_cierres es local-only.")
        return 1

    entries = build_manifest()
    if args.check:
        try:
            data = yaml.safe_load(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
        except (yaml.YAMLError, OSError) as exc:
            print(f"ERROR: no se pudo leer {OUT} ({exc})")
            return 1
        diffs = manifest_diff(data, entries)
        if diffs:
            for msg in diffs:
                print(msg)
            return 1
        print(f"manifiesto sincronizado: {len(entries)} cierres")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Manifiesto de cierre long-form. Generado por scripts/build_cierres.py.\n"
        "# estado: completo | parcial | legacy. No inventa artefactos.\n"
        "# research_*/ es local y no se versiona; este manifiesto es la evidencia versionada.\n\n"
    )
    OUT.write_text(header + yaml.safe_dump({"cierres": entries}, allow_unicode=True, sort_keys=False), encoding="utf-8")
    counts = {}
    for entry in entries:
        counts[entry["estado"]] = counts.get(entry["estado"], 0) + 1
    print(f"cierres: {len(entries)} | {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
