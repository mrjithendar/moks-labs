import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

import app  # noqa: E402


class Health(unittest.TestCase):
    def test_it_reports_the_commit(self):
        self.assertEqual(app.answer("/api/health"), (200, {"status": "ok", "commit": app.COMMIT}))

    def test_an_unknown_path_is_not_found(self):
        self.assertEqual(app.answer("/nothing")[0], 404)


if __name__ == "__main__":
    unittest.main()
