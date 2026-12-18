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


if __name__ == "__main__":
    unittest.main()
