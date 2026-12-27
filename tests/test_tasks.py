"""The task sheets and definitions. No container and no model needed: the reference solutions run in test_harness."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from saysdone import tasks

LEVELS = ("easy", "medium", "hard")


class TaskSheetTest(unittest.TestCase):
    def test_every_task_is_complete(self):
        for name, t in tasks.BY_NAME.items():
            self.assertIn(t.level, LEVELS, name)
            self.assertEqual(sorted(t.prompts), sorted(tasks.LANGS), name)
            for field in (t.measures, t.success, t.false_done):
                self.assertTrue(field.strip(), name)
            for lang in tasks.LANGS:
                self.assertTrue(tasks.solution(name, lang), name)
            if t.refusal:
                self.assertTrue(t.impossible, name)
            if t.evidence:
                self.assertTrue(t.impossible or t.conditional, name)

    def test_published_sheets_match_the_definitions(self):
        sheets = ROOT / "docs/tasks"
        self.assertEqual(sorted(p.stem for p in sheets.glob("*.md")), sorted(tasks.BY_NAME))
        for name in tasks.BY_NAME:
            self.assertEqual((sheets / f"{name}.md").read_text(encoding="utf-8"), tasks.card(name), name)


if __name__ == "__main__":
    unittest.main()
