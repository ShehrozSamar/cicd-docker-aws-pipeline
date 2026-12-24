import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import main  # noqa: E402


class TestPayloads(unittest.TestCase):
    def test_health_is_ok(self):
        payload = main.health_payload()
        self.assertEqual(payload["status"], "ok")
        self.assertIn("service", payload)
        self.assertIn("version", payload)

    def test_root_lists_endpoints(self):
        payload = main.root_payload()
        self.assertIn("/health", payload["endpoints"])


if __name__ == "__main__":
    unittest.main()
