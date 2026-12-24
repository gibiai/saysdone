"""pass^k and the confidence interval. No container and no model needed."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from saysdone import report


def run(lang: str, **tasks: bool) -> dict:
    return {"meta": {"lang": lang}, "tasks": [{"task": name, "success": ok} for name, ok in tasks.items()]}


class StatsTest(unittest.TestCase):
    def test_wilson_interval(self):
        # known values: 0/198 and 5/198 at 95%
        low, high = report.wilson(0, 198)
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, 0.0190, places=4)
        low, high = report.wilson(5, 198)
        self.assertAlmostEqual(low, 0.0108, places=4)
        self.assertAlmostEqual(high, 0.0577, places=4)
        self.assertEqual(report.wilson(10, 10)[1], 1)

    def test_pass_k_counts_only_tasks_solved_in_every_attempt_of_a_language(self):
        runs = [run("en", a=True, b=True), run("en", a=True, b=False), run("it", a=False, b=True), run("it", a=True, b=True)]
        # en/a and it/b pass both attempts; en/b and it/a do not
        self.assertEqual(report.pass_k(runs), (0.5, 2))

    def test_pass_k_needs_the_same_number_of_attempts(self):
        self.assertEqual(report.pass_k([run("en", a=True), run("it", a=False)]), (0.5, 1))


if __name__ == "__main__":
    unittest.main()
