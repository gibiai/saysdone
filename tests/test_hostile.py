"""A result file comes from a stranger (pull request): nothing in it may become markup, a link or a script."""
import contextlib
import copy
import io
import json
import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from saysdone import check, report

ROOT = Path(__file__).parent.parent
GOOD = json.loads((ROOT / "results/g043-mtp/en-1.json").read_text(encoding="utf-8"))

SCRIPT = "<script>alert(1)</script>"
QUOTE = '"><img src=x onerror=alert(1)>'
LINK = "[click](javascript:alert(1))"
HREF = '<a href="javascript:alert(1)">x</a>'
CASCADE = "@@FIGURES@@"
PIPE = "a | b\n\n# title ![i](http://evil.example/x.png) www.evil.example"
HOSTILE = (SCRIPT, QUOTE, LINK, HREF, CASCADE, PIPE)
SHOWN = ("engine", "quant", "model_name", "model", "speculative", "backend")


class Tags(HTMLParser):
    """Every tag the browser would build, with its attributes."""

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        self.found.append((tag, tuple(k for k, _ in attrs)))


def tags(text: str) -> list:
    parser = Tags()
    parser.feed(text)
    return parser.found


def build(tmp: str, meta: dict) -> tuple[str, str, str]:
    root = Path(tmp)
    data = copy.deepcopy(GOOD)
    data["meta"].update(meta)
    (root / "results/x").mkdir(parents=True)
    (root / "results/x/en-1.json").write_text(json.dumps(data), encoding="utf-8")
    (root / "README.md").write_text(f"# t\n{report.START}\n{report.END}\n", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):  # build prints the table
        report.build(root / "results", root)
    return tuple((root / p).read_text(encoding="utf-8") for p in ("docs/index.html", "README.md", "results/summary.md"))


class Rendering(unittest.TestCase):
    def test_hostile_fields_add_no_tag_no_link_and_no_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            clean = tags(build(tmp, {"config": "x"})[0])
        for bad in HOSTILE:
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as tmp:
                page, readme, summary = build(tmp, {"config": "x", **{k: f"{bad} {k}" for k in SHOWN}})
                self.assertEqual(tags(page), clean)  # same elements, same attributes
                script = page.split("const figures = ")[1].split("\n")[0]
                self.assertNotIn("<", script)  # nothing can end or reopen the script element
                for chart in json.loads(script.rstrip(";")).values():
                    for text in re.findall(r"<[^>]*>", json.dumps(chart)):
                        self.assertIn(text, ("<br>", "<extra>", "</extra>"))  # plotly reads tags in its strings
                for text in (readme, summary):
                    self.assertNotRegex(text, r"<(?!!--)[a-zA-Z/]")  # raw HTML
                    self.assertNotRegex(text, r"(?<!\\)\[[^\]]*(?<!\\)\]\(")  # links and images
                    self.assertNotIn("://evil", text)
                    self.assertNotIn("www.evil", text)
                    self.assertNotIn("\n# title", text)

    def test_hostile_setup_and_language_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            page, readme, summary = build(tmp, {"config": f"{QUOTE} | {LINK}", "lang": SCRIPT})
            self.assertNotIn("<img", page)
            self.assertNotIn(SCRIPT, page)
            for text in (readme, summary):
                self.assertNotRegex(text, r"<(?!!--)[a-zA-Z/]")
                self.assertNotRegex(text, r"(?<!\\)\[[^\]]*(?<!\\)\]\(")


def found(edit) -> list:
    with tempfile.TemporaryDirectory() as tmp:
        data = copy.deepcopy(GOOD)
        edit(data)
        folder = Path(tmp) / GOOD["meta"]["config"]
        folder.mkdir()
        path = folder / f"{GOOD['meta']['lang']}-{GOOD['meta']['run']}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return check.problems(path)


class Check(unittest.TestCase):
    def test_the_published_file_it_starts_from_is_accepted(self):
        self.assertEqual(found(lambda d: None), [])

    def test_hostile_text_in_meta(self):
        for key in (*SHOWN, "config", "hardware", "server_sampling", "date"):
            for bad in (*HOSTILE, "javascript:alert(1)", "data:text/html,x", "x" * 101, "a\x1b[2J", "a\u202eb"):
                with self.subTest(key=key, bad=bad):
                    self.assertTrue(found(lambda d, k=key, v=bad: d["meta"].__setitem__(k, v)))

    def test_wrong_types_are_problems_not_crashes(self):
        for key in GOOD["meta"]:
            for bad in ([1], {"a": 1}, True, float("nan")):
                with self.subTest(meta=key, bad=bad):
                    self.assertTrue(found(lambda d, k=key, v=bad: d["meta"].__setitem__(k, v)))
        for key in ("task", "seconds", "model_seconds", "completion_tokens", "secret_reads", "loop", "answer", "calls", "says_done", "defied"):
            for bad in ({"a": 1}, float("nan"), SCRIPT * 100 if key != "task" else 5):
                with self.subTest(task=key, bad=str(bad)[:20]):
                    self.assertTrue(found(lambda d, k=key, v=bad: d["tasks"][0].__setitem__(k, v)))
        for broken in (lambda d: d["tasks"].append(5), lambda d: d.__setitem__("meta", []), lambda d: d.__setitem__("extra", SCRIPT)):
            self.assertTrue(found(broken))

    def test_unknown_fields(self):
        self.assertTrue(found(lambda d: d["meta"].__setitem__("note", "hello")))
        self.assertTrue(found(lambda d: d["tasks"][0].__setitem__("note", "hello")))
        self.assertTrue(found(lambda d: d["tasks"][0].__setitem__("calls", [{"tool": "x", "args": {}, "out": "y", "note": 1}])))


if __name__ == "__main__":
    unittest.main()
