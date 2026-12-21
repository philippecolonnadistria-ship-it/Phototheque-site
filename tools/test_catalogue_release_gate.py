import unittest
from catalogue_release_gate import validate

class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id="fixture", title_fr="Test", title_original="Test",
                        source_url="https://example.invalid/source",
                        rights_url="https://example.invalid/rights",
                        rights_reviewed=True, image_file="fixture.jpg",
                        geography_evidence="Synthetic test only")
        self.audit = [dict(file="fixture.jpg", decoded=True, sha256="fixture")]

    def test_valid_fixture(self):
        self.assertEqual(validate([self.row], self.audit, minimum=1), [])

    def test_minimum(self):
        self.assertTrue(validate([self.row], self.audit))

    def test_rights_and_image_required(self):
        self.row["rights_reviewed"] = False
        errors = validate([self.row], [], minimum=1)
        self.assertTrue(any("rights review" in e for e in errors))
        self.assertTrue(any("image not verified" in e for e in errors))

    def test_duplicate(self):
        errors = validate([self.row, self.row.copy()], self.audit, minimum=2)
        self.assertTrue(any("duplicate id" in e for e in errors))
        self.assertTrue(any("duplicate image" in e for e in errors))

    def test_cinema_dimensions(self):
        self.row["category"] = "Affiches de cinéma"
        errors = validate([self.row], self.audit, minimum=1)
        for field in ("original_width_mm", "original_height_mm", "dimensions_source_url"):
            self.assertTrue(any(field in e for e in errors))

if __name__ == "__main__":
    unittest.main()
