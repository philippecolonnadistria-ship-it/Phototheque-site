"""Offline tests: python -m unittest discover -s tools -p test_verify_image_decode.py."""
import unittest
from io import BytesIO
from PIL import Image
from verify_image_decode import verify

class DecodeTests(unittest.TestCase):
    def jpeg(self):
        stream = BytesIO()
        Image.new("RGB", (64, 48), "red").save(stream, format="JPEG")
        return stream.getvalue()

    def test_valid(self):
        self.assertEqual(verify(self.jpeg()), {"width": 64, "height": 48, "decoded": True})

    def test_truncated(self):
        with self.assertRaises((ValueError, OSError)):
            verify(self.jpeg()[:-20])

    def test_not_jpeg(self):
        with self.assertRaises((ValueError, OSError)):
            verify(b"not an image")

if __name__ == "__main__":
    unittest.main()
