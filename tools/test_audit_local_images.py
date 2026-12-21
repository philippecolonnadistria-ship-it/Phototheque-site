import tempfile
import unittest
from pathlib import Path
from PIL import Image
from audit_local_images import audit

class AuditTests(unittest.TestCase):
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(audit(Path(d)), [])

    def test_valid_invalid_and_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            Image.new("RGB", (32, 24)).save(root / "a.jpg")
            (root / "b.jpeg").write_bytes(b"invalid")
            (root / "ignore.txt").write_text("ignore")
            rows = audit(root)
            self.assertEqual([r["file"] for r in rows], ["a.jpg", "b.jpeg"])
            self.assertTrue(rows[0]["decoded"])
            self.assertFalse(rows[1]["decoded"])
            self.assertEqual(len(rows[0]["sha256"]), 64)

if __name__ == "__main__":
    unittest.main()
