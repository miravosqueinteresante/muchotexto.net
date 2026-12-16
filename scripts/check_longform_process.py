#!/usr/bin/env python3
"""Gate de proceso long-form: exige los artefactos y un minimo de contenido.

Uso:
    python scripts/check_longform_process.py --staged
    python scripts/check_longform_process.py --range <before> <after>
    python scripts/check_longform_process.py --all
    python scripts/check_longform_process.py _posts/archivo.md

`--all` barre todos los posts (no solo los cambiados) y se usa en CI:
valida la estructura contra el manifiesto `_data/cierres.yml` sin exigir
las carpetas `research_*` locales, que no se versionan.

No valida la verdad de los datos; valida que el proceso deje evidencia.
La verdad sigue requiriendo fact-check humano/agente.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from site_counts import NON_ANALYSIS  # noqa: E402


def git(*args: str) -> list[str]:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def changed_posts(args: argparse.Namespace) -> tuple[list[str], set[str]]:
    if args.staged:
        posts = git("diff", "--cached", "--name-only", "--diff-filter=ACM", "--", "_posts/")
        new = set(git("diff", "--cached", "--name-only", "--diff-filter=A", "--", "_posts/"))
        return posts, new
    if args.range:
        before, after = args.range
        posts = git("diff", "--name-only", "--diff-filter=ACM", before, after, "--", "_posts/")
        new = set(git("diff", "--name-only", "--diff-filter=A", before, after, "--", "_posts/"))
        return posts, new
    return args.paths, set()


def all_posts() -> list[str]:
    """Todos los posts del repo, para el barrido completo de CI."""
    return [
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "_posts").glob("*.md"))
    ]


BASELINE_REL = Path("scripts") / "longform_baseline.txt"


def baseline_path() -> Path:
    return ROOT / BASELINE_REL


def finding_key(error: str) -> str:
    """Normaliza un hallazgo para el baseline: sin prefijo y sin números volátiles."""
    message = re.sub(r"^(Formato|Proceso):\s*", "", error)
    return re.sub(r"\d+", "N", message).strip()


def load_baseline() -> set[str]:
    path = baseline_path()
    if not path.exists():
        return set()
    entries = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "\t" in line:
            entries.add(line)
    return entries


def write_baseline(entries: set[str]) -> None:
    path = baseline_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Deuda congelada del barrido --all: slug<TAB>hallazgo normalizado.\n"
        "# Se paga artículo por artículo; al corregir un hallazgo, eliminar su línea.\n"
    )
    path.write_text(header + "\n".join(sorted(entries)) + "\n", encoding="utf-8")


def category(text: str) -> str:
    m = re.search(r"^categories:\s*(.+)$", text, re.MULTILINE)
    return m.group(1) if m else ""


def manifest_entry(post: Path) -> dict | None:
    manifest = ROOT / "_data" / "cierres.yml"
    if not manifest.exists():
        return None
    try:
        data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
        for entry in data.get("cierres", []):
            if entry.get("slug") == post.stem:
                return entry
    except yaml.YAMLError:
        pass
    return None


def research_dir(post: Path) -> Path:
    slug = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", post.stem)
    entry = manifest_entry(post)
    if entry and entry.get("research_dir"):
        return ROOT / entry["research_dir"]
    return ROOT / f"research_{slug}"


def nonempty_lines(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(1 for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip())


def findings_chars(directory: Path) -> int:
    total = 0
    for path in directory.glob("findings_*.md"):
        total += len(path.read_text(encoding="utf-8", errors="ignore"))
    return total


def check_post(path: Path, is_new: bool, require_local: bool = True, check_urls: bool = True, ultimos_3: list[dict] | None = None) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8", errors="ignore")
    if "articulos" not in category(text):
        return errors

    from validate_publish import get_last_n_posts
    recent = get_last_n_posts(3) if ultimos_3 is None else ultimos_3

    if path.stem in NON_ANALYSIS:
        # Ensayo/bienvenida: no es análisis, no exige research_* ni plantilla
        # long-form. Se mantienen los chequeos generales de validate_publish.
        try:
            from validate_publish import check_post as validate_post
            validation_errors, _ = validate_post(
                str(path), recent, require_cierre=False, check_urls=check_urls
            )
            return [f"Formato: {error}" for error in validation_errors]
        except Exception as exc:
            return [f"Formato: no se pudo ejecutar validate_publish ({exc})"]

    entry = manifest_entry(path)
    directory = research_dir(path)
    rel = directory.relative_to(ROOT)
    local = directory.is_dir()

    if not local:
        if require_local:
            return [f"Proceso: falta la carpeta '{rel}/'"]
        if not entry or entry.get("estado") != "completo" or entry.get("faltantes"):
            return [f"Proceso: falta '{rel}/' y el manifiesto no la registra como completa"]

    if local:
        if is_new and nonempty_lines(directory / "brief.md") < 5:
            errors.append(f"Proceso: falta '{rel}/brief.md' o tiene menos de 5 respuestas")

        minimums = {
            "research_plan.md": 3,
            "gap_report.md": 5,
            "spotcheck.md": 5,
        }
        for name, minimum in minimums.items():
            count = nonempty_lines(directory / name)
            if count < minimum:
                errors.append(f"Proceso: '{rel}/{name}' vacio o incompleto ({count} lineas utiles)")

        if findings_chars(directory) < 500:
            errors.append(f"Proceso: '{rel}/findings_*.md' vacio o demasiado corto")

    try:
        from validate_publish import check_post as validate_post
        validation_errors, _ = validate_post(str(path), recent, require_cierre=local, check_urls=check_urls)
        errors.extend(f"Formato: {error}" for error in validation_errors)
    except Exception as exc:
        errors.append(f"Formato: no se pudo ejecutar validate_publish ({exc})")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--staged", action="store_true")
    group.add_argument("--range", nargs=2, metavar=("BEFORE", "AFTER"))
    group.add_argument("--all", action="store_true")
    parser.add_argument("--write-baseline", action="store_true")
    parser.add_argument("paths", nargs="*")
    args = parser.parse_args()
    if not args.staged and not args.range and not args.all and not args.paths:
        parser.error("indica --staged, --range, --all o al menos un post")
    if args.write_baseline and not args.all:
        parser.error("--write-baseline solo tiene sentido con --all")

    if args.all:
        posts, new = all_posts(), set()
    else:
        posts, new = changed_posts(args)
    errors: list[str] = []
    findings: list[tuple[str, str]] = []
    for raw in posts:
        path = ROOT / raw
        if path.suffix != ".md" or not path.exists():
            continue
        for error in check_post(path, raw in new, require_local=not (args.range or args.all), check_urls=not args.all, ultimos_3=[] if args.all else None):
            findings.append((path.stem, error))

    if args.all:
        current = {f"{slug}\t{finding_key(error)}" for slug, error in findings}
        if args.write_baseline:
            write_baseline(current)
            print(f"Baseline: {len(current)} hallazgo(s) guardados en {BASELINE_REL.as_posix()}.")
            findings = []
        else:
            baseline = load_baseline()
            known = current & baseline
            resolved = baseline - current
            if known:
                print(f"Deuda congelada: {len(known)} hallazgo(s) conocidos del baseline.")
            if resolved and any(ROOT.glob("research_*")):
                print(f"Baseline con {len(resolved)} entrada(s) ya resueltas: quitar del archivo.")
            findings = [(slug, error) for slug, error in findings if f"{slug}\t{finding_key(error)}" not in baseline]
    errors.extend(f"{slug}: {error}" for slug, error in findings)

    # CI no tiene research_*/ (está en .gitignore): la deriva se bloquea solo en local,
    # y un checkout limpio no debe quedar impedido ni tentado a regenerar a ciegas.
    if not args.range:
        if any(ROOT.glob("research_*")):
            try:
                from build_cierres import build_manifest, manifest_diff
                data = yaml.safe_load((ROOT / "_data" / "cierres.yml").read_text(encoding="utf-8")) or {}
                errors.extend(f"Manifiesto: {msg}" for msg in manifest_diff(data, build_manifest(ROOT)))
            except Exception as exc:
                errors.append(f"Manifiesto: no se pudo verificar ({exc})")
        else:
            print("OMITE: verificación del manifiesto sin artefactos locales (research_* no versionado).")

    if errors:
        print(f"X Proceso long-form incompleto ({len(errors)} hallazgo(s)):")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("OK: proceso long-form con evidencia completa.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
