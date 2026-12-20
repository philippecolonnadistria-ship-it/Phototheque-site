import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("importer", Path(__file__).with_name("import-aic-dump.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class ImportTests(unittest.TestCase):
    def test_filter_and_deduplicate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            base = dict(id=1, title="Example", image_id="example", is_public_domain=True)
            for i, row in enumerate([base, base, dict(base,id=2,is_public_domain=False),dict(base,id=3,image_id=None),dict(base,id=4)]):
                (root / f"{i}.json").write_text(json.dumps(row), encoding="utf-8")
            (root / "broken.json").write_text("{", encoding="utf-8")
            rows = module.collect(root, 2)
            self.assertEqual([r["id"] for r in rows], [1,4])
            self.assertTrue(all(r["review_status"] == "pending" and r["title_fr"] is None for r in rows))
            self.assertTrue(all(r["image_status"] == "unverified" for r in rows))
    def test_insufficient_records(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):
                module.collect(d, 100)

if __name__ == "__main__":
    unittest.main()
