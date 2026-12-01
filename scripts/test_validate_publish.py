#!/usr/bin/env python3
"""
test_validate_publish.py — regresiones del gate de publicacion.

Sin framework externo: `python scripts/test_validate_publish.py` (unittest).
Cubre el parseo de `categories: [articulos]` y la deteccion de entradas
de "Próximamente" que ya fueron publicadas (incluido el modo --check).
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import validate_publish as vp  # noqa: E402

POST_PUBLICADO = "_posts/2026-11-25-paraguay-lectura-ia.md"
POST_SIN_RELACION = "_posts/2026-09-16-los-contratos-secretos-de-ande.md"
TITULO_PUBLICADO = "Paraguay comprende cada vez menos lo que lee, y la IA no explica todo"
BULLET_VIEJO = "- Paraguay lee cada vez menos: qué tiene que ver la IA (y qué no)"


class TestCategorias(unittest.TestCase):
    def test_categories_forma_lista_se_normaliza(self):
        self.assertEqual(
            vp.extract_frontmatter_field("categories: [articulos]\n", "categories"),
            "articulos",
        )

    def test_categories_forma_escalar_se_mantiene(self):
        self.assertEqual(
            vp.extract_frontmatter_field("categories: articulos\n", "categories"),
            "articulos",
        )

    def test_ultimos_posts_incluyen_forma_lista(self):
        titulos = [p["title"] for p in vp.get_last_n_posts(80)]
        self.assertIn(TITULO_PUBLICADO, titulos)


class TestHealthCheckTodasLasUrls(unittest.TestCase):
    """El health-check no puede dejar sin revisar las fuentes después de la 10ª."""

    def _post_con_urls(self, cantidad: int) -> str:
        fuentes = "\n".join(
            f"{i}. [Fuente {i}](https://example.com/nota-{i})"
            for i in range(1, cantidad + 1)
        )
        contenido = (
            "---\n"
            'title: "Prueba de health check de fuentes"\n'
            'description: "Descripcion de prueba para el health check de fuentes externas."\n'
            "date: 2026-11-30\n"
            "categories: articulos\n"
            "pilar: 1\n"
            "tags: prueba\n"
            "resumen: Prueba\n"
            "---\n\n"
            "Cuerpo de prueba.\n\n"
            "## Fuentes\n\n"
            f"{fuentes}\n"
        )
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".md", delete=False, encoding="utf-8"
        )
        tmp.write(contenido)
        tmp.close()
        self.addCleanup(os.unlink, tmp.name)
        return tmp.name

    def test_revisa_todas_las_urls_externas(self):
        class Respuesta:
            status = 200

        path = self._post_con_urls(12)
        with mock.patch("urllib.request.urlopen", return_value=Respuesta()) as urlopen:
            vp.check_post(path, [], require_cierre=False)

        self.assertEqual(urlopen.call_count, 12)


class TestProximamente(unittest.TestCase):
    """Inyecta un 'Próximamente' viejo en memoria, sin mutar el repo."""

    def setUp(self):
        self._read_original = vp.read_file
        self.pillar = os.path.join(vp.REPO_DIR, "ia-en-paraguay.markdown")
        original = self._read_original(self.pillar)
        stub = original.replace(
            "<!-- PILAR:5:FIN -->",
            f"<!-- PILAR:5:FIN -->\n\n**Próximamente:**\n\n{BULLET_VIEJO}\n",
            1,
        )
        self.assertNotEqual(stub, original, "el pilar debe tener el marcador PILAR:5:FIN")

        def read_patched(path):
            if os.path.abspath(path) == os.path.abspath(self.pillar):
                return stub
            return self._read_original(path)

        vp.read_file = read_patched

    def tearDown(self):
        vp.read_file = self._read_original

    def _errores_proximamente(self, post):
        errors, _ = vp.check_ecosistema([post], [])
        return [e for e in errors if "Proximamente" in e]

    def test_ecosistema_detecta_entrada_plana_publicada(self):
        self.assertTrue(
            self._errores_proximamente(POST_PUBLICADO),
            "check_ecosistema debe detectar el articulo publicado que sigue en Próximamente",
        )

    def test_ecosistema_no_marca_articulo_sin_relacion(self):
        self.assertEqual(self._errores_proximamente(POST_SIN_RELACION), [])

    def test_check_mode_incluye_la_misma_deteccion(self):
        errores = vp.check_proximamente([POST_PUBLICADO])
        self.assertTrue(errores, "--check debe correr el mismo gate de Próximamente")


if __name__ == "__main__":
    unittest.main(verbosity=2)
