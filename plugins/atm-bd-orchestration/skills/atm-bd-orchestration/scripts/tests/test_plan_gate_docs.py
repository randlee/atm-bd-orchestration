"""The Plan Gate keeps the plan-PR rule the atm-bd kit no longer states (#1083, row L4)."""
import unittest
from pathlib import Path


class PlanGateDocsTests(unittest.TestCase):
    def test_plan_gate_states_the_plan_branch_and_plan_pr(self):
        skill = (Path(__file__).resolve().parents[2] / "SKILL.md").read_text()
        gate = " ".join(skill[skill.index("## Plan Gate"):].split("\n## ", 1)[0].split())
        self.assertIn("`plan/phase-<x>`, cut from the trunk", gate)
        self.assertIn("opens its PR to the trunk", gate)
        self.assertIn("re-run `sprint-review` and commit the DAG with the plan file change, which updates the plan PR", gate)


if __name__ == "__main__":
    unittest.main()
