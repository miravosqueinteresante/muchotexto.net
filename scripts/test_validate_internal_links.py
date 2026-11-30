#!/usr/bin/env python3
"""Test del gate de enlaces internos de validate_publish.py."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import validate_publish as vp  # noqa: E402

PILAR = "[Observatorio](/ia-en-paraguay/)"
FAQ = '<script type="application/ld+json">{"@type": "FAQPage"}</script>'


def post_body(links: str) -> str:
    return f"""---
layout: post
title: "Artículo de prueba"
description: "Descripción de prueba con acentos y longitud suficiente para validar el artículo."
categories: articulos
---

Cuerpo de prueba. {PILAR}

{links}

{FAQ}
"""


class TestInternalLinks(unittest.TestCase):
    def test_no_cuenta_la_pilar(self):
        body = f"{PILAR}\n[Artículo]({{% post_url 2026-05-16-peter-thiel-paraguay-experimento %}})"
        links = vp.count_contextual_internal_links(body)
        self.assertEqual(len(links), 1)
        self.assertFalse(any("ia-en-paraguay" in link for link in links))

    def test_deduplica(self):
        body = "[Uno](/a/) [Dos](/a/) [Tres]({% post_url 2026-05-16-peter-thiel-paraguay-experimento %})"
        self.assertEqual(len(vp.count_contextual_internal_links(body)), 2)

    def test_gate_falla_sin_enlaces_contextuales(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(post_body(""))
            path = f.name
        try:
            errors, _ = vp.check_post(path, [], require_cierre=False)
            self.assertTrue(
                any("Enlaces internos contextuales insuficientes" in e for e in errors),
                errors,
            )
        finally:
            os.unlink(path)

    def test_gate_pasa_con_dos_enlaces(self):
        links = (
            "[Thiel]({% post_url 2026-05-16-peter-thiel-paraguay-experimento %}) "
            "[QR]({% post_url 2026-10-20-qr-hub-paraguay %})"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(post_body(links))
            path = f.name
        try:
            errors, _ = vp.check_post(path, [], require_cierre=False)
            self.assertFalse(
                any("Enlaces internos contextuales insuficientes" in e for e in errors),
                errors,
            )
        finally:
            os.unlink(path)

    def test_cli_bloquea_sin_enlaces(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(post_body(""))
            path = f.name
        try:
            result = subprocess.run(
                [sys.executable, os.path.join(HERE, "validate_publish.py"), "--check", path],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("Enlaces internos contextuales insuficientes", result.stdout)
        finally:
            os.unlink(path)


class TestAuditoriaDeArticulosPublicados(unittest.TestCase):
    """La deuda en posts ya publicados no puede escapar del gate."""

    def _repo(self, posts: dict) -> str:
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, "_posts"))
        for name, body in posts.items():
            with open(os.path.join(root, "_posts", name), "w", encoding="utf-8") as f:
                f.write(body)
        return root

    def _manifest(self, root: str, estados: dict) -> None:
        os.makedirs(os.path.join(root, "_data"), exist_ok=True)
        with open(os.path.join(root, "_data", "cierres.yml"), "w", encoding="utf-8") as f:
            yaml.safe_dump(
                {"cierres": [{"slug": slug, "estado": estado} for slug, estado in estados.items()]},
                f,
                allow_unicode=True,
            )

    def _cli(self, argv: list) -> tuple[int, str]:
        original = vp.REPO_DIR
        vp.REPO_DIR = self.root
        self.addCleanup(setattr, vp, "REPO_DIR", original)
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["validate_publish.py", *argv]):
            with contextlib.redirect_stdout(out):
                with self.assertRaises(SystemExit) as raised:
                    vp.main()
        return raised.exception.code, out.getvalue()

    def test_detecta_articulo_publicado_con_un_solo_enlace(self):
        root = self._repo({
            "2026-01-01-malo.md": post_body("[Uno](/a/)"),
            "2026-01-02-bueno.md": post_body("[Uno](/a/) [Dos](/b/)"),
            "2026-01-03-pulso.md": "---\ncategories: pulso-paraguay\n---\nSin enlaces\n",
        })
        self.assertEqual(
            vp.find_posts_with_few_internal_links(root),
            [("2026-01-01-malo", 1)],
        )

    def test_excluye_post_congelado_por_cierre_parcial(self):
        root = self._repo({"2026-01-01-malo.md": post_body("[Uno](/a/)")})
        self._manifest(root, {"2026-01-01-malo": "parcial"})
        self.assertEqual(vp.find_posts_with_few_internal_links(root), [])

    def test_incluye_post_con_cierre_completo(self):
        root = self._repo({"2026-01-01-malo.md": post_body("[Uno](/a/)")})
        self._manifest(root, {"2026-01-01-malo": "completo"})
        self.assertEqual(
            vp.find_posts_with_few_internal_links(root),
            [("2026-01-01-malo", 1)],
        )

    def test_cli_check_links_falla_cuando_hay_deuda(self):
        self.root = self._repo({
            "2026-01-01-malo.md": post_body("[Uno](/a/)"),
        })
        code, out = self._cli(["--check-internal-links"])
        self.assertEqual(code, 1, out)
        self.assertIn("2026-01-01-malo", out)

    def test_cli_check_links_pasa_cuando_no_hay_deuda(self):
        self.root = self._repo({
            "2026-01-02-bueno.md": post_body("[Uno](/a/) [Dos](/b/)"),
            "2026-01-03-pulso.md": "---\ncategories: pulso-paraguay\n---\nSin enlaces\n",
        })
        code, out = self._cli(["--check-internal-links"])
        self.assertEqual(code, 0, out)

    def _excepciones(self, root: str, entries: list) -> None:
        os.makedirs(os.path.join(root, "_data"), exist_ok=True)
        with open(os.path.join(root, "_data", "enlaces_internos_excepciones.yml"), "w", encoding="utf-8") as f:
            yaml.safe_dump({"excepciones": entries}, f, allow_unicode=True)

    def test_excepcion_documentada_excluye_post(self):
        root = self._repo({"2026-01-01-malo.md": post_body("[Uno](/a/)")})
        self._excepciones(root, [{
            "slug": "2026-01-01-malo",
            "motivo": "Deuda previa con URLs de homepage pendiente de fact-check.",
            "tarea": "Backfill de fuentes específicas",
        }])
        self.assertEqual(vp.find_posts_with_few_internal_links(root), [])

    def test_excepcion_sin_motivo_no_excluye(self):
        root = self._repo({"2026-01-01-malo.md": post_body("[Uno](/a/)")})
        os.makedirs(os.path.join(root, "_data"), exist_ok=True)
        with open(os.path.join(root, "_data", "enlaces_internos_excepciones.yml"), "w", encoding="utf-8") as f:
            yaml.safe_dump({"excepciones": [{"slug": "2026-01-01-malo", "tarea": "Tarea"}]}, f)
        self.assertEqual(
            vp.find_posts_with_few_internal_links(root),
            [("2026-01-01-malo", 1)],
        )

    def test_excluye_ensayo_no_analysis(self):
        root = self._repo({
            "2026-06-10-que-es-realmente-el-futbol.md": post_body("[Uno](/a/)"),
        })
        self.assertEqual(vp.find_posts_with_few_internal_links(root), [])

    def test_ensayo_no_analysis_omite_requisitos_de_analisis(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        path = os.path.join(root, "2026-06-10-que-es-realmente-el-futbol.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(post_body(""))
        errors, _ = vp.check_post(path, [], require_cierre=True)
        self.assertFalse(
            any(
                token in e
                for e in errors
                for token in ("TL;DR", "Fuentes", "pilar obligatorio", "Enlaces internos contextuales")
            ),
            errors,
        )

    def test_ensayo_conserva_validacion_de_titulo(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        path = os.path.join(root, "2026-06-10-que-es-realmente-el-futbol.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\ncategories: articulos\n---\n\nCuerpo sin título.\n")
        errors, _ = vp.check_post(path, [], require_cierre=True)
        self.assertTrue(any("titulo" in e.lower() for e in errors), errors)

    def test_detecta_excepcion_obsoleta(self):
        root = self._repo({"2026-01-01-bueno.md": post_body("[Uno](/a/) [Dos](/b/)")})
        self._excepciones(root, [{
            "slug": "2026-01-01-bueno",
            "motivo": "Deuda ya saldada.",
            "tarea": "Cerrar excepción",
        }])
        self.assertEqual(
            vp.find_stale_internal_link_exceptions(root),
            ["2026-01-01-bueno"],
        )


if __name__ == "__main__":
    unittest.main()
