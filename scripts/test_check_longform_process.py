#!/usr/bin/env python3
"""Test del gate de proceso: un ensayo no es un análisis."""

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_longform_process as clp  # noqa: E402


class TestGateDeProcesoNoAnalysis(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "_posts").mkdir()
        (self.root / "_data").mkdir()
        original = clp.ROOT
        clp.ROOT = self.root
        self.addCleanup(setattr, clp, "ROOT", original)

    def _post(self, name: str, text: str) -> Path:
        path = self.root / "_posts" / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_ensayo_no_exige_carpeta_de_investigacion(self):
        path = self._post(
            "2026-06-10-que-es-realmente-el-futbol.md",
            "---\nlayout: post\ntitle: \"Un ensayo\"\n"
            "description: \"Descripción del ensayo.\"\ncategories: articulos\n"
            "pilar: 5\nresumen: \"Blurb\"\ntags: cultura\n---\n\nCuerpo sin TL;DR.\n",
        )
        self.assertEqual(clp.check_post(path, is_new=False, require_local=True), [])

    def test_analisis_si_exige_carpeta_de_investigacion(self):
        path = self._post(
            "2026-01-01-analisis-nuevo.md",
            "---\nlayout: post\ntitle: \"Un análisis\"\n"
            "description: \"Descripción del análisis.\"\ncategories: articulos\n---\n\nCuerpo.\n",
        )
        errors = clp.check_post(path, is_new=False, require_local=True)
        self.assertTrue(any("falta la carpeta" in e for e in errors), errors)

    def test_ensayo_conserva_chequeos_generales(self):
        path = self._post(
            "2026-06-10-que-es-realmente-el-futbol.md",
            "---\ncategories: articulos\n---\n\nCuerpo sin título.\n",
        )
        errors = clp.check_post(path, is_new=False, require_local=True)
        self.assertTrue(any("titulo" in e.lower() for e in errors), errors)


class TestGateManifiesto(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "_posts").mkdir()
        (self.root / "_data").mkdir()
        original = clp.ROOT
        clp.ROOT = self.root
        self.addCleanup(setattr, clp, "ROOT", original)
        (self.root / "_posts" / "2026-01-01-noticia.md").write_text(
            "---\ncategories: noticias\n---\nCuerpo.\n", encoding="utf-8"
        )
        (self.root / "_data" / "cierres.yml").write_text(
            "cierres:\n- slug: 2026-01-01-fantasma\n  estado: completo\n"
            "  research_dir: research_fantasma\n",
            encoding="utf-8",
        )
        artifacts = self.root / "research_fantasma"
        artifacts.mkdir()
        for name in ("research_plan.md", "gap_report.md", "spotcheck.md"):
            (artifacts / name).write_text("contenido suficiente\n", encoding="utf-8")
        (artifacts / "findings_1.md").write_text("x" * 600, encoding="utf-8")

    def run_main(self, *args):
        original = sys.argv
        sys.argv = ["check_longform_process.py", *args]
        self.addCleanup(setattr, sys, "argv", original)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = clp.main()
        return code, out.getvalue()

    def test_detecta_deriva_en_modo_local(self):
        code, output = self.run_main("_posts/2026-01-01-noticia.md")
        self.assertEqual(code, 1)
        self.assertTrue(any("Manifiesto:" in line for line in output.splitlines()), output)

    def test_omite_deriva_sin_artefactos_locales(self):
        shutil.rmtree(self.root / "research_fantasma")
        code, output = self.run_main("_posts/2026-01-01-noticia.md")
        self.assertEqual(code, 0, output)
        self.assertIn("sin artefactos", output)
        self.assertNotIn("Manifiesto:", output)

    def test_no_verifica_deriva_en_range_de_ci(self):
        with mock.patch.object(clp, "changed_posts", return_value=([], set())):
            code, output = self.run_main("--range", "HEAD~1", "HEAD")
        self.assertEqual(code, 0)
        self.assertNotIn("Manifiesto:", output)


if __name__ == "__main__":
    unittest.main()
