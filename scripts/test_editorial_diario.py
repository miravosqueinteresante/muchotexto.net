"""Tests de la generación de Editorial: selección determinista del Pulso,
fecha de publicación e idempotencia. Ejecutar con unittest discover.
"""
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import editorial_diario as ed

PULSOS = [
    "2026-11-25-inteligencia-artificial-pulso-tech-paraguay.md",
    "2026-11-26-infraestructura-digital-pulso-tech-paraguay.md",
    "2026-11-27-infraestructura-digital-pulso-tech-paraguay.md",
    "2026-11-28-inteligencia-artificial-pulso-tech-paraguay.md",
]

HOY = datetime(2026, 11, 29, 2, 49, tzinfo=ed.PARAGUAY_TZ)


def make_pulsos(tmp: str) -> None:
    """Simula un checkout limpio de GitHub Actions: todos con el mismo mtime."""
    for name in PULSOS:
        fecha = name[:10]
        Path(tmp, name).write_text(
            '---\ntitle: "Pulso de prueba"\n---\n\n'
            f"PULSO_{fecha} — noticia de IA, energía y datos en Paraguay.\n",
            encoding="utf-8",
        )
    for name in PULSOS:
        os.utime(Path(tmp, name), (1700000000, 1700000000))


def run_main(tmp: str, call_gemini, save_editorial_post, now: datetime = HOY):
    """Ejecuta main() sin red y sin escribir fuera del directorio temporal."""
    with (
        patch.object(ed, "POSTS_DIR", tmp),
        patch.object(ed, "GEMINI_API_KEY", "fake-key"),
        patch.object(ed, "now_py", return_value=now),
        patch.object(ed, "call_gemini", side_effect=call_gemini),
        patch.object(ed, "save_editorial_post", side_effect=save_editorial_post),
    ):
        ed.main()


class EditorialDiarioTests(unittest.TestCase):
    def test_selecciona_pulso_mas_reciente_por_fecha_no_por_mtime(self):
        """El bug de producción: el 27 y 28 eligieron el Pulso del 25."""
        seen = {}

        def fake_gemini(content, *args, **kwargs):
            seen["content"] = content
            return "# Titular de prueba\n\nCuerpo de la editorial."

        with tempfile.TemporaryDirectory() as tmp:
            make_pulsos(tmp)
            run_main(
                tmp,
                fake_gemini,
                lambda *a, **k: "fake.md",
            )

        self.assertIn("PULSO_2026-11-28", seen.get("content", ""))

    def test_fecha_del_post_es_la_del_pulso_incluso_si_el_cron_se_atrasa(self):
        """El cron del 29 (00:00 UTC = 21:00 PYT del 28) se ejecuta ~6h tarde:
        ya es 30 local. La Editorial del 29 no debe saltarse ni fecharse 30.
        """
        seen = {}

        def fake_save(title, body, date=None):
            seen["date"] = date
            return "fake.md"

        with tempfile.TemporaryDirectory() as tmp:
            make_pulsos(tmp)
            Path(tmp, "2026-11-29-energia-pulso-tech-paraguay.md").write_text(
                '---\ntitle: "Pulso de prueba"\n---\n\nPULSO_2026-11-29.\n',
                encoding="utf-8",
            )
            atrasado = datetime(2026, 11, 30, 3, 0, tzinfo=ed.PARAGUAY_TZ)
            run_main(
                tmp,
                lambda *a, **k: "# Titular de prueba\n\nCuerpo.",
                fake_save,
                now=atrasado,
            )

        self.assertEqual(seen.get("date"), "2026-11-29")

    def test_no_llama_a_la_api_si_ya_existe_editorial_del_dia(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_pulsos(tmp)
            # La Editorial de hoy analiza el Pulso del 28: si ya existe, no se regenera.
            Path(tmp, "2026-11-28-editorial-preexistente-editorial.md").write_text(
                "CONTENIDO PREEXISTENTE", encoding="utf-8"
            )

            def no_deberia_llamarse(*args, **kwargs):
                self.fail("Se llamó a la API aunque ya existía la Editorial del día")

            run_main(tmp, no_deberia_llamarse, lambda *a, **k: "fake.md")

    def test_no_sobrescribe_un_archivo_existente(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(
                tmp, "2026-11-29-titular-de-prueba-para-editorial-editorial.md"
            )
            target.write_text("CONTENIDO ORIGINAL", encoding="utf-8")
            with (
                patch.object(ed, "POSTS_DIR", tmp),
                patch.object(
                    ed, "write_title", lambda *a, **k: "Titular de prueba para editorial"
                ),
                patch.object(
                    ed,
                    "write_meta_description",
                    lambda *a, **k: "Descripcion de prueba suficientemente larga.",
                ),
            ):
                ed.save_editorial_post(
                    "Titular de prueba para editorial", "Cuerpo nuevo.", "2026-11-29"
                )

            self.assertEqual(target.read_text(encoding="utf-8"), "CONTENIDO ORIGINAL")

    def test_genera_editorial_cuando_el_cuerpo_ya_trae_dos_enlaces(self):
        """Regresión del fallo UnboundLocalError del 5-dic-2026.

        El import local ``import glob, os, re`` dentro de ``if link_count < 2``
        convertía ``re`` en variable local de toda la función. Si el cuerpo ya
        traía >=2 ``post_url``, la rama no se ejecutaba y ``re.sub`` fallaba.
        """
        body = (
            "Cuerpo de la editorial con enlaces internos.\n\n"
            "{% post_url 2026-12-01-uno %} y {% post_url 2026-12-02-dos %}\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch.object(ed, "POSTS_DIR", tmp),
                patch.object(
                    ed,
                    "write_title",
                    lambda *a, **k: "Titular de regresion para editorial",
                ),
                patch.object(
                    ed,
                    "write_meta_description",
                    lambda *a, **k: "Descripcion de prueba suficientemente larga.",
                ),
                patch.object(ed, "add_internal_links", lambda b: b),
            ):
                path = ed.save_editorial_post("Titular inicial", body, "2026-12-04")

            self.assertTrue(os.path.exists(path))
            with open(path, encoding="utf-8") as f:
                content = f.read()
            self.assertIn("{% post_url 2026-12-01-uno %}", content)
            self.assertIn("{% post_url 2026-12-02-dos %}", content)

    def test_rechaza_pulso_demasiado_antiguo(self):
        seen = {}

        def fake_gemini(content, *args, **kwargs):
            seen["content"] = content
            return "# Titular\n\nCuerpo."

        with tempfile.TemporaryDirectory() as tmp:
            make_pulsos(tmp)
            future = datetime(2026, 12, 10, 2, 49, tzinfo=ed.PARAGUAY_TZ)
            with (
                patch.object(ed, "POSTS_DIR", tmp),
                patch.object(ed, "GEMINI_API_KEY", "fake-key"),
                patch.object(ed, "now_py", return_value=future),
                patch.object(ed, "call_gemini", side_effect=fake_gemini),
                patch.object(ed, "save_editorial_post", side_effect=lambda *a, **k: "x"),
            ):
                with self.assertRaises(SystemExit):
                    ed.main()

        self.assertNotIn("content", seen)


if __name__ == "__main__":
    unittest.main()
