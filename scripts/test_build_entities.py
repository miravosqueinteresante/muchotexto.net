#!/usr/bin/env python3
"""Test del override manual de artículos en entidades."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import build_entities as be  # noqa: E402


class TestManualArticles(unittest.TestCase):
    def test_carga_regulacion_sin_keyerror(self):
        entries = be.load_observatory_entries()
        self.assertIn("regulacion", entries)

    def test_agrega_y_no_duplica(self):
        related = [{"title": "Existente", "url": "/a/", "date": "", "context": "", "score": 1}]
        entity = {"manual_articles": [
            {"title": "Existente", "url": "/a/", "context": "dup"},
            {"title": "Nuevo", "url": "/b/", "context": "ctx"},
        ]}
        out = be.merge_manual_articles(related, entity)
        self.assertEqual({a["url"] for a in out}, {"/a/", "/b/"})
        self.assertEqual(next(a for a in out if a["url"] == "/a/")["context"], "dup")
        self.assertTrue(all(a["score"] == 2 for a in out))


class TestSchemaYUrlOficial(unittest.TestCase):
    def _entity(self, **extra):
        base = {
            "slug": "peter-thiel", "name": "Peter Thiel", "name_full": "Peter Thiel",
            "description": "Cofundador de PayPal.", "category": "geopolitica",
        }
        base.update(extra)
        return base

    def test_emite_schema_type_y_url_oficial(self):
        page = be.generate_entity_page(
            self._entity(schema_type="Person", url_oficial="https://example.org/thiel"), [], {}
        )
        self.assertIn("entity_schema_type: Person", page)
        self.assertIn("entity_url: https://example.org/thiel", page)

    def test_sin_url_oficial_no_emite_entity_url(self):
        page = be.generate_entity_page(self._entity(schema_type="Person"), [], {})
        self.assertIn("entity_schema_type: Person", page)
        self.assertNotIn("entity_url:", page)


    def test_meta_description_deriva_del_entity_description(self):
        desc = (
            "Cofundador de PayPal, Palantir Technologies y Founders Fund. "
            "El 13 de mayo de 2026 se reunió en Mburuvicha Róga con el presidente Santiago Peña "
            "para conversar sobre capital privado en IA, energía y tecnología financiera."
        )
        page = be.generate_entity_page(self._entity(description=desc), [], {})
        lines = page.splitlines()
        meta = lines[lines.index("description: >") + 1].strip()
        self.assertGreaterEqual(len(meta), 120)
        self.assertLessEqual(len(meta), 160)
        self.assertIn("PayPal", meta)
        self.assertTrue(meta.startswith("Peter Thiel"))

    def test_meta_description_corta_cae_al_template(self):
        page = be.generate_entity_page(self._entity(description="Cofundador de PayPal."), [], {})
        meta = next(l.strip() for l in page.splitlines() if l.strip().startswith("Perfil de Peter Thiel"))
        self.assertGreaterEqual(len(meta), 120)
        self.assertLessEqual(len(meta), 160)


class TestIndiceArticuloEntidades(unittest.TestCase):
    def test_invierte_mapa_y_ordena(self):
        entities = [{"slug": "ande", "name": "ANDE"}, {"slug": "bcp", "name": "BCP"}]
        entity_articles = {
            "ande": [{"url": "/a/"}, {"url": "/b/"}],
            "bcp": [{"url": "/a/"}],
            "sin-arts": [],
        }
        idx = be.article_entity_index(entity_articles, entities)
        self.assertEqual([e["slug"] for e in idx["/a/"]], ["ande", "bcp"])
        self.assertEqual(idx["/b/"], [{"slug": "ande", "name": "ANDE"}])
        self.assertNotIn("/c/", idx)

    def test_slug_sin_entidad_usa_el_slug_como_nombre(self):
        idx = be.article_entity_index({"huerfana": [{"url": "/x/"}]}, [])
        self.assertEqual(idx["/x/"][0]["name"], "huerfana")


class TestNombresAmbiguos(unittest.TestCase):
    def test_una_solo_matchea_el_nombre_completo(self):
        self.assertEqual(
            be.match_names("UNA", "Universidad Nacional de Asunción"),
            ["Universidad Nacional de Asunción"],
        )

    def test_nombre_normal_intenta_sigla_y_luego_completo(self):
        self.assertEqual(
            be.match_names("ANDE", "Administración Nacional de Electricidad"),
            ["ANDE", "Administración Nacional de Electricidad"],
        )


if __name__ == "__main__":
    unittest.main()
