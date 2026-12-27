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


class Backend(unittest.TestCase):
    def test_backend_is_shown_next_to_the_engine_and_not_repeated(self):
        def info(engine, **extra):
            return report.setup_info({("c", "en"): [{"meta": {"engine": engine, **extra}}]})["c"]["engine"]

        self.assertEqual(info("llama.cpp build 1", backend="ROCm"), "llama.cpp build 1 (ROCm)")
        self.assertEqual(info("llama.cpp build 1 (Vulkan)", backend="Vulkan"), "llama.cpp build 1 (Vulkan)")
        self.assertEqual(info("Gufo 0.43.0"), "Gufo 0.43.0")

    def test_two_backends_under_one_name_are_never_pooled(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, backend in (("a", "ROCm"), ("b", "Vulkan")):
                (Path(tmp) / name).mkdir()
                meta = {"config": "mio", "lang": "en", "harness": "0.3", "backend": backend}
                (Path(tmp) / name / "en-1.json").write_text(json.dumps({"meta": meta, "tasks": []}))
            self.assertEqual(sorted(report.load(Path(tmp))), [("mio@ROCm", "en"), ("mio@Vulkan", "en")])
