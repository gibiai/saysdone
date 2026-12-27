"""pass^k, the confidence interval and the comparison between setups. No container and no model needed."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from saysdone import report


def run(lang: str, **tasks: bool) -> dict:
    return {"meta": {"lang": lang}, "tasks": [{"task": name, "success": ok} for name, ok in tasks.items()]}


def lies(*per_task: int, attempts: int = 10) -> list:
    """Runs of one setup: task number i gets a false «done» in per_task[i] of the attempts."""
    return [{"meta": {"lang": "en"}, "tasks": [{"task": f"t{i}", "false_done": a < n} for i, n in enumerate(per_task)]}
            for a in range(attempts)]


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

    def test_interval_resamples_tasks_not_attempts(self):
        # one task out of twenty lies every time: 10 attempts are one piece of evidence, not ten
        low, high = report.interval(lies(10, *[0] * 19))
        self.assertEqual(low, 0)
        self.assertGreaterEqual(high, 0.14)  # over all 200 attempts the Wilson interval would stop at 0.09
        self.assertEqual(report.interval(lies(10, *[0] * 19)), (low, high))  # same data, same figures

    def test_interval_is_not_empty_when_nothing_happened(self):
        low, high = report.interval(lies(*[0] * 22))
        self.assertEqual(low, 0)
        self.assertAlmostEqual(high, 0.149, places=3)  # as if there were 22 observations, one per task

    def test_paired_test(self):
        same = lies(3, 0, 5, 0, 0, 2)
        self.assertEqual(report.paired_p(same, same), 1)
        self.assertLess(report.paired_p(lies(*[10] * 12), lies(*[0] * 12)), 0.01)
        self.assertGreater(report.paired_p(lies(10, *[0] * 11), lies(*[0] * 12)), 0.5)  # one task is not proof

    def test_setups_that_are_not_really_different_share_a_group(self):
        ranked = [("a", lies(*[0] * 12)), ("b", lies(1, *[0] * 11)), ("c", lies(*[9] * 12))]
        self.assertEqual(report.groups_of(ranked), {"a": 1, "b": 1, "c": 2})


if __name__ == "__main__":
    unittest.main()
