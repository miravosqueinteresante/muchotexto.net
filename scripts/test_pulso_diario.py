#!/usr/bin/env python3
"""Idempotencia del Pulso Diario: una sola edición por fecha."""

import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import pulso_diario as pd  # noqa: E402

CONTENT_A = """PULSO TECH PARAGUAY
📅 lunes 30 de noviembre de 2026  |  🕐 Ultima actualizacion: 09:00

Energía y data centers en Paraguay

ANDE reportó 943 MW contratados para consumo intensivo.

📊 Relevancia: Alta
"""

CONTENT_B = """PULSO TECH PARAGUAY
📅 lunes 30 de noviembre de 2026  |  🕐 Ultima actualizacion: 10:00

Inteligencia artificial en Paraguay

Un modelo local se usa en trámites públicos.

📊 Relevancia: Media
"""

FIXED_NOW = datetime(2026, 11, 30, 9, 0, tzinfo=pd.PARAGUAY_TZ)


class PulsoTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.posts = Path(tmp.name) / "_posts"
        self.posts.mkdir()
        self.patchers = [
            mock.patch.object(pd, "POSTS_DIR", str(self.posts)),
            mock.patch.object(pd, "now_py", return_value=FIXED_NOW),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def posts_del_dia(self, date="2026-11-30"):
        return sorted(self.posts.glob(f"{date}-*pulso-tech-paraguay.md"))


class TestSavePostIdempotente(PulsoTestCase):
    def setUp(self):
        super().setUp()
        patcher = mock.patch.object(pd, "GEMINI_API_KEY", None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_doble_ejecucion_deja_un_solo_post_y_no_sobrescribe(self):
        first = pd.save_post(CONTENT_A)
        second = pd.save_post(CONTENT_B)

        self.assertEqual(first, second)
        self.assertEqual(len(self.posts_del_dia()), 1)
        self.assertIn("Energía y data centers en Paraguay", Path(first).read_text(encoding="utf-8"))

    def test_pulso_de_otra_fecha_no_bloquea_el_actual(self):
        (self.posts / "2026-11-29-infraestructura-digital-pulso-tech-paraguay.md").write_text(
            "edición anterior", encoding="utf-8"
        )

        path = pd.save_post(CONTENT_B)

        self.assertEqual(len(self.posts_del_dia()), 1)
        self.assertTrue(Path(path).exists())

    def test_editorial_de_la_misma_fecha_no_cuenta_como_pulso(self):
        (self.posts / "2026-11-30-red-electrica-base-del-futuro-digital-editorial.md").write_text(
            "editorial", encoding="utf-8"
        )

        path = pd.save_post(CONTENT_B)

        self.assertEqual(len(self.posts_del_dia()), 1)
        self.assertTrue(Path(path).exists())


class TestMainIdempotente(PulsoTestCase):
    def test_main_omite_generacion_si_ya_existe_el_pulso_de_hoy(self):
        (self.posts / "2026-11-30-energia-y-data-centers-pulso-tech-paraguay.md").write_text(
            "edición existente", encoding="utf-8"
        )
        with mock.patch.object(pd, "GEMINI_API_KEY", "clave-de-prueba"), \
             mock.patch.object(pd, "collect_news") as news, \
             mock.patch.object(pd, "build_prompt") as prompt, \
             mock.patch.object(pd, "call_gemini") as generate, \
             mock.patch.object(pd, "save_post") as save:
            pd.main()

        news.assert_not_called()
        prompt.assert_not_called()
        generate.assert_not_called()
        save.assert_not_called()

    def test_main_dos_ejecuciones_dejan_un_solo_archivo(self):
        with mock.patch.object(pd, "GEMINI_API_KEY", "clave-de-prueba"), \
             mock.patch.object(pd, "collect_news", return_value=([], [])), \
             mock.patch.object(pd, "build_prompt", return_value="prompt"), \
             mock.patch.object(pd, "call_gemini", side_effect=[CONTENT_A, CONTENT_B]), \
             mock.patch.object(pd, "write_title", return_value="Titular de prueba"), \
             mock.patch.object(
                 pd, "write_meta_description",
                 return_value="Descripcion de prueba para el pulso diario paraguayo.",
             ):
            pd.main()
            pd.main()

        self.assertEqual(len(self.posts_del_dia()), 1)


if __name__ == "__main__":
    unittest.main()
