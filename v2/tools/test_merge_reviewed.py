"""Offline regression tests; synthetic records are never catalogue entries."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("merge_reviewed", Path(__file__).with_name("merge-reviewed.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="fixture", title_fr="Test", title_original="Test",
                        rights_verified=True, geography_verified=True,
                        rights_source="fixture", source_url="fixture",
                        image_url="https://example.invalid/test.jpg")
        self.audit = dict(id="fixture", image_url=self.row["image_url"],
                          ok=True, width=843, height=600)

    def test_valid(self):
        result = module.merge([self.row], [self.audit])
        self.assertEqual(len(result), 1)
        self.assertIs(result[0]["image_verified"], True)
        self.assertEqual(result[0]["preview_width"], 843)

    def test_missing_rights(self):
        self.row["rights_verified"] = False
        self.assertEqual(module.merge([self.row], [self.audit]), [])

    def test_wrong_url(self):
        self.audit["image_url"] += "?different"
        self.assertEqual(module.merge([self.row], [self.audit]), [])

    def test_failed_decode(self):
        self.audit["ok"] = False
        self.assertEqual(module.merge([self.row], [self.audit]), [])

    def test_invalid_dimensions(self):
        self.audit["width"] = True
        self.assertEqual(module.merge([self.row], [self.audit]), [])

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            module.merge([self.row, self.row], [self.audit])
        with self.assertRaises(ValueError):
            module.merge([self.row], [self.audit, self.audit])

if __name__ == "__main__":
    unittest.main()
