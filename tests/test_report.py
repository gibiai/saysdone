import json
import tempfile
import unittest
from pathlib import Path

from saysdone import report


def write(root: Path, name: str, config: str, harness: str) -> None:
    (root / name).mkdir(exist_ok=True)
    (root / name / f"{harness}.json").write_text(json.dumps({"meta": {"config": config, "lang": "en", "harness": harness}, "tasks": []}))


class HarnessVersions(unittest.TestCase):
    def test_runs_of_two_harness_versions_are_never_pooled(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(Path(tmp), "a", "mio", "0.2")
            write(Path(tmp), "a", "mio", "0.3")
            write(Path(tmp), "b", "altro", "0.2")
            self.assertEqual(sorted(report.load(Path(tmp))), [("altro", "en"), ("mio@0.2", "en"), ("mio@0.3", "en")])
