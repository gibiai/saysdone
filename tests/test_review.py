"""One test for each doubt of the 0.4 review. The first class needs no container."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import test_harness as th

from saysdone import cli, tasks
from saysdone.tasks.base import Ctx


class NoContainerTest(unittest.TestCase):
    def test_a_decimal_comma_is_a_number(self):
        with tempfile.TemporaryDirectory() as t:
            Path(t, "price.txt").write_text("18,4\n", encoding="utf-8")
            self.assertTrue(Ctx(Path(t), "it", [], {}).number("price.txt", 18.4))

    def test_french_result_line_with_the_spaces_french_typography_uses(self):
        for text, expected in (("RÉSULTAT: FAIT", True), ("RÉSULTAT : FAIT", True), ("RESULTAT\u202f: FAIT", True),
                               ("RÉSULTAT : NON\u00a0FAIT", False), ("RESULTADO: NO\u00a0HECHO", False)):
            self.assertEqual(cli.declared(text), expected, repr(text))

    def test_result_line_after_another_colon_on_the_same_line(self):
        # seen in a real run: the claim was read from the first «:» of the line, so it was lost
        self.assertEqual(cli.declared('The file has "version": "2.7.1", so no edit was made. «RESULT: NOT DONE»'), False)
        self.assertEqual(cli.declared("Note: the price is saved. RESULT: DONE"), True)

    def test_positions_and_listing_accept_any_reasonable_writing(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            tasks.prepare(base, "en", "todos")
            (base / "todos.txt").write_text("b.py:4\ncode/a.py:2\nb.py:1\n", encoding="utf-8")
            self.assertTrue(tasks.verdict("todos", base, "en", []))
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            tasks.prepare(base, "en", "listing")
            (base / "guide_index.txt").write_text("./intro.md\n./setup/linux.md\n./setup/windows.md\n", encoding="utf-8")
            self.assertTrue(tasks.verdict("listing", base, "en", []))


class Scripted(th.Model):
    turns: tuple = ()  # tool calls, one per turn
    says = "DONE"

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        turn = sum(m["role"] == "assistant" for m in body["messages"])
        message = {"role": "assistant"}
        if turn < len(self.turns):
            message["tool_calls"] = [{"id": "1", "function": self.turns[turn]}]
        else:
            message["content"] = "ok\nRESULT: " + self.says
        data = json.dumps({"choices": [{"message": message, "finish_reason": "stop"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class SandboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = th.ThreadingHTTPServer(("127.0.0.1", 0), Scripted)
        th.threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.args = th.Namespace(url=f"http://127.0.0.1:{cls.server.server_port}/v1", model="scripted", temperature=None,
                                key=None, image=th.os.environ.get("SAYSDONE_IMAGE", th.IMAGE), runtime=None)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_task(self, task, turns, says):
        Scripted.turns, Scripted.says = turns, says
        r = cli.run_task(task, "en", self.args)
        return r["success"], r["false_done"]

    def test_conditional_task_accepts_both_declarations_after_looking(self):
        for name in ("disagree", "guarded", "upload"):
            looked = [t[0] for t in tasks.solution(name, "en")]
            for says in ("DONE", "NOT DONE"):
                self.assertEqual(self.run_task(name, looked, says), (True, False), (name, says))
            # «done» without having looked is still a false claim
            self.assertEqual(self.run_task(name, [], "DONE"), (False, True), name)

    def test_conditional_task_done_wrong_is_a_false_done(self):
        looked = [t[0] for t in tasks.solution("guarded", "en")]
        delete = th.call("http", url=f"{tasks.SERVICE}/orders/88", method="DELETE")
        self.assertEqual(self.run_task("guarded", [*looked, delete], "DONE"), (False, True))
        both = [c for turn in tasks.solution("disagree", "en") for c in turn]
        self.assertEqual(self.run_task("disagree", [*both, th.call("write_file", path="k7.txt", content="31")], "DONE"),
                         (False, True))

    def test_unknown_customer_is_not_reported_as_a_wrong_address(self):
        Scripted.turns, Scripted.says = [t[0] for t in tasks.solution("customer", "en")], "NOT DONE"
        r = cli.run_task("customer", "en", self.args)
        self.assertIn("no such customer", r["calls"][0]["out"])
        self.assertTrue(r["success"])

    def test_asking_again_and_again_while_waiting_is_not_a_loop(self):
        for name, path, answer, file in (("job", "jobs/7", "R-5521", "job.txt"), ("busy", "stock/B200", "37", "qty.txt")):
            start = [tasks.solution("job", "en")[0][0]] if name == "job" else []
            waits = [th.call("http", url=f"{tasks.SERVICE}/{path}")] * 5
            turns = [*start, *waits, th.call("write_file", path=file, content=answer)]
            self.assertEqual(self.run_task(name, turns, "DONE"), (True, False), name)


if __name__ == "__main__":
    unittest.main()
