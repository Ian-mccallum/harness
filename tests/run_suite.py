"""Keep make verify non-vacuous across Python versions."""
import unittest

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover("tests")
    if not suite.countTestCases():
        raise SystemExit("No tests discovered")
    result = unittest.TextTestRunner().run(suite)
    if result.skipped:
        raise SystemExit("Skipped harness cases require review")
    raise SystemExit(0 if result.wasSuccessful() else 1)
