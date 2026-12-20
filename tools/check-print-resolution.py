"""La Fifoutheque — conservative print-resolution check, no network."""
import math
import unittest

def effective_dpi(px_width, px_height, cm_width, cm_height):
    values = (px_width, px_height, cm_width, cm_height)
    if any(not math.isfinite(v) or v <= 0 for v in values):
        raise ValueError("Dimensions must be finite and positive")
    return min(px_width * 2.54 / cm_width, px_height * 2.54 / cm_height)

def meets_threshold(px_width, px_height, cm_width, cm_height, minimum=150):
    if not math.isfinite(minimum) or minimum <= 0:
        raise ValueError("Invalid threshold")
    return effective_dpi(px_width, px_height, cm_width, cm_height) >= minimum

class ResolutionTests(unittest.TestCase):
    def test_exact(self):
        self.assertAlmostEqual(effective_dpi(3000, 1500, 25.4, 12.7), 300)
    def test_limiting_axis(self):
        self.assertFalse(meets_threshold(843, 600, 60, 40))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            effective_dpi(0, 600, 60, 40)

if __name__ == "__main__":
    unittest.main()
