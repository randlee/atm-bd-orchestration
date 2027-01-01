from __future__ import annotations

import unittest

from plan_contract import model_matches


class ModelMatchesTest(unittest.TestCase):
    def test_sol_takes_hard_work(self):
        self.assertTrue(model_matches("gpt-5.6-sol", "hard"))
        self.assertFalse(model_matches("gpt-5.6-sol", "fast"))


if __name__ == "__main__":
    unittest.main()
