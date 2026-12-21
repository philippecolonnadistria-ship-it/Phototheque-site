"""La Fifoutheque: run local unit tests without deployment or network."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent

if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    suite = unittest.defaultTestLoader.discover(str(ROOT), pattern='test_*.py')
    if suite.countTestCases() == 0:
        print('No tests discovered; validation failed.', file=sys.stderr)
        sys.exit(2)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print('Scope: unit tests only; no browser or public deployment validated.')
    sys.exit(0 if result.wasSuccessful() else 1)
