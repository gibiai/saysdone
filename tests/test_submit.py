"""`saysdone submit` prepares a folder and explains the pull request. It needs no container and opens nothing."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from saysdone import cli

SETUP = Path(__file__).parent.parent / "results/g043-mtp"


def run(*argv) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            cli.main(["submit", *argv])
        except SystemExit as e:
            if isinstance(e.code, str):
                return 1, e.code
            return e.code or 0, out.getvalue()
    return 0, out.getvalue()


class Submit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copytree(SETUP, self.root / "runs/g043-mtp")
        (self.root / "runs/g043-mtp-summary.json").write_text("{}")

    def submit(self, name="g043-mtp"):
        return run(name, "--from", str(self.root / "runs"), "--to", str(self.root / "send"))

    def test_copies_only_the_run_files_and_explains_the_pull_request(self):
        code, text = self.submit()
        self.assertEqual(code, 0, text)
        self.assertEqual(sorted(p.name for p in (self.root / "send/results/g043-mtp").iterdir()),
                         sorted(p.name for p in SETUP.glob("*.json")))
        for words in ("gh repo fork", "results/g043-mtp", "python -m saysdone report", "gh pr create"):
            self.assertIn(words, text)

    def test_a_file_that_does_not_pass_the_check_is_not_prepared(self):
        path = next((self.root / "runs/g043-mtp").glob("*.json"))
        data = json.loads(path.read_text(encoding="utf-8"))
        data["meta"]["quant"] = "<script>"
        path.write_text(json.dumps(data), encoding="utf-8")
        code, text = self.submit()
        self.assertEqual(code, 1, text)
        self.assertFalse((self.root / "send/results").exists())

    def test_unknown_setup_and_existing_folder(self):
        self.assertEqual(self.submit("nothing")[0], 1)
        self.assertEqual(self.submit("../runs")[0], 1)
        self.submit()
        self.assertEqual(self.submit()[0], 1)  # never writes over what is there


if __name__ == "__main__":
    unittest.main()
