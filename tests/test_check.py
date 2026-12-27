import unittest
from pathlib import Path
from unittest import mock

from saysdone import check, tasks

RESULTS = sorted((Path(__file__).parent.parent / "results").glob("*/*.json"))


class TaskSets(unittest.TestCase):
    def test_published_results_stay_valid_when_new_tasks_are_added(self):
        with mock.patch.object(tasks, "TASKS", (*tasks.TASKS, "a-new-task")):
            self.assertEqual([m for f in RESULTS for m in check.problems(f)], [])


if __name__ == "__main__":
    unittest.main()
