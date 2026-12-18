"""La Fifoutheque — synthetic fixtures only. Run python tools/test-aic-candidates.py."""
import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location("aic", pathlib.Path(__file__).with_name("aic-candidates.py"))
aic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aic)

class Candidates(unittest.TestCase):
    def setUp(self):
        self.record = dict(id=1, title="Fixture", image_id="fixture", is_public_domain=True, place_of_origin="France")

    def test_candidate_never_published(self):
        c = aic.candidate(self.record)
        for key in ("publish", "image_verified", "commercial_rights_reviewed"):
            self.assertIs(c[key], False)

    def test_reject_missing_fields(self):
        for key in ("id", "title", "image_id", "is_public_domain"):
            d = dict(self.record)
            del d[key]
            self.assertIsNone(aic.candidate(d))

    def test_reject_non_boolean_rights(self):
        for value in (False, "true", 1, None):
            self.assertIsNone(aic.candidate(dict(self.record, is_public_domain=value)))

    def test_geography_not_inferred(self):
        c = aic.candidate(self.record)
        self.assertEqual(c["creation_place"], "France")
        self.assertIsNone(c["depicted_place"])

    def test_no_invented_translation(self):
        c = aic.candidate(self.record)
        self.assertIsNone(c["title_fr"])
        self.assertIsNone(c["title_original"])

if __name__ == "__main__":
    unittest.main()
