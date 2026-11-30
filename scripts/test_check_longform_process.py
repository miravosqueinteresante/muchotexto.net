#!/usr/bin/env python3
"""Test del gate de proceso: un ensayo no es un análisis."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
