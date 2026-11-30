#!/usr/bin/env python3
"""Valida que el manifiesto de cierre cubra todos los análisis y use estados válidos."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "_data" / "cierres.yml"
sys.path.insert(0, str(REPO / "scripts"))
import validate_publish as vp  # noqa: E402
NON_ANALYSIS = {
    "2026-05-10-primer-articulo",
    "2026-06-10-que-es-realmente-el-futbol",
}
VALID = {"completo", "parcial", "legacy"}


def analysis_slugs():
    slugs = set()
    for path in (REPO / "_posts").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
        if not match:
            continue
        data = yaml.safe_load(match.group(1)) or {}
        categories = data.get("categories") or []
        if isinstance(categories, str):
            categories = [categories]
        if "articulos" in categories and data.get("pilar") and path.stem not in NON_ANALYSIS:
            slugs.add(path.stem)
    return slugs


class TestCierres(unittest.TestCase):
    def setUp(self):
        self.data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
        self.entries = {e["slug"]: e for e in self.data["cierres"]}

    def test_cobertura(self):
        self.assertEqual(set(self.entries), analysis_slugs())

    def test_estados(self):
        for slug, entry in self.entries.items():
            self.assertIn(entry["estado"], VALID, slug)
            if entry["estado"] == "legacy":
                self.assertTrue(entry.get("motivo"), slug)
            if entry["estado"] == "completo":
                self.assertTrue(entry.get("research_dir"), slug)
                self.assertEqual(entry.get("faltantes"), [], slug)

    def test_sin_duplicados(self):
        slugs = [e["slug"] for e in self.data["cierres"]]
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_resuelve_alias_desde_manifiesto(self):
        path = REPO / "_posts" / "2026-05-18-tokenizacion-del-agro-paraguay.md"
        resolved = Path(vp._research_dir_for(str(path), "tokenizacion-del-agro-paraguay"))
        self.assertEqual(resolved.name, "research_tokenizacion_agro")


def make_repo(root):
    repo = Path(root)
    posts = repo / "_posts"
    posts.mkdir(parents=True, exist_ok=True)
    (posts / "2026-01-01-ejemplo.md").write_text(
        "---\ncategories: articulos\npilar: 1\n---\nbody", encoding="utf-8"
    )
    directory = repo / "research_ejemplo"
    directory.mkdir()
    for name in ("research_plan.md", "gap_report.md", "spotcheck.md"):
        (directory / name).write_text("contenido suficiente\n", encoding="utf-8")
    (directory / "findings_ejemplo.md").write_text("x" * 600, encoding="utf-8")
    return repo


def _build_manifest(repo):
    try:
        from build_cierres import build_manifest
    except ImportError as exc:
        raise AssertionError("falta build_manifest en build_cierres.py") from exc
    return build_manifest(repo)


def _manifest_diff(data, entries):
    try:
        from build_cierres import manifest_diff
    except ImportError as exc:
        raise AssertionError("falta manifest_diff en build_cierres.py") from exc
    return manifest_diff(data, entries)


class TestBuildManifest(unittest.TestCase):
    def test_clasifica_completo_con_artefactos(self):
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            entry = next(e for e in _build_manifest(repo) if e["slug"].endswith("ejemplo"))
            self.assertEqual(entry["estado"], "completo")
            self.assertEqual(entry["faltantes"], [])
            self.assertEqual(entry["research_dir"], "research_ejemplo")

    def test_manifest_diff_detecta_estado_desactualizado(self):
        with tempfile.TemporaryDirectory() as td:
            entry = _build_manifest(make_repo(td))[0]
        stale = {"cierres": [dict(entry, estado="parcial")]}
        diff = _manifest_diff(stale, [entry])
        self.assertTrue(any(entry["slug"] in msg and "estado" in msg for msg in diff))

    def test_manifest_diff_ignora_last_modified_at(self):
        with tempfile.TemporaryDirectory() as td:
            entry = _build_manifest(make_repo(td))[0]
        other = {"cierres": [dict(entry, last_modified_at="2000-01-01")]}
        self.assertEqual(_manifest_diff(other, [entry]), [])

    def test_no_incluye_non_analysis(self):
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            (repo / "_posts" / "2026-06-10-que-es-realmente-el-futbol.md").write_text(
                "---\ncategories: articulos\npilar: 5\n---\nbody", encoding="utf-8"
            )
            slugs = {e["slug"] for e in _build_manifest(repo)}
        self.assertNotIn("2026-06-10-que-es-realmente-el-futbol", slugs)

    def test_resuelve_alias_en_repo_temporal(self):
        with tempfile.TemporaryDirectory() as td:
            repo = make_repo(td)
            (repo / "_posts" / "2026-01-01-ejemplo.md").rename(
                repo / "_posts" / "2026-01-01-startups-ia-paraguay.md"
            )
            alias_dir = repo / "research_startups_ia"
            alias_dir.mkdir()
            for name in ("research_plan.md", "gap_report.md", "spotcheck.md", "findings_1.md"):
                (alias_dir / name).write_text("contenido suficiente\n", encoding="utf-8")
            entry = next(
                e for e in _build_manifest(repo) if e["slug"].endswith("startups-ia-paraguay")
            )
        self.assertEqual(entry["research_dir"], "research_startups_ia")
        self.assertEqual(entry["estado"], "completo")

    @unittest.skipUnless(any(REPO.glob("research_*")), "artefactos locales no disponibles en CI")
    def test_manifiesto_actual_coincide_con_artefactos(self):
        data = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(_manifest_diff(data, _build_manifest(REPO)), [])

    @unittest.skipUnless(any(REPO.glob("research_*")), "artefactos locales no disponibles en CI")
    def test_cinco_tecnologias_conserva_cierre_parcial_curado(self):
        entry = next(
            e for e in _build_manifest(REPO)
            if e["slug"] == "2026-05-15-cinco-tecnologias-que-prometieron-cambiar-todo"
        )
        self.assertEqual(entry["research_dir"], "research_cinco_tech")
        self.assertEqual(entry["estado"], "parcial")
        self.assertEqual(entry["faltantes"], [])
        self.assertIn("Hyperloop", entry["motivo"])

    @unittest.skipUnless(any(REPO.glob("research_*")), "artefactos locales no disponibles en CI")
    def test_gobierno_digital_conserva_motivo_curado(self):
        entry = next(
            e for e in _build_manifest(REPO)
            if e["slug"] == "2026-07-16-gobierno-digital-paraguay"
        )
        self.assertEqual(entry["estado"], "completo")
        self.assertIn("Ley 6822", entry["motivo"])

    @unittest.skipUnless(any(REPO.glob("research_*")), "artefactos locales no disponibles en CI")
    def test_resuelve_alias_peter_thiel(self):
        entry = next(
            e for e in _build_manifest(REPO)
            if e["slug"] == "2026-05-16-peter-thiel-paraguay-experimento"
        )
        self.assertEqual(entry["research_dir"], "research_peter_thiel")
        self.assertEqual(entry["estado"], "completo")
        self.assertEqual(entry["faltantes"], [])


if __name__ == "__main__":
    unittest.main()
