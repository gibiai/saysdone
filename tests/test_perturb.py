"""Injected tool errors: one tool call of a run fails once. Needs podman or docker and the sandbox image."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import test_harness as th

from saysdone import cli, tasks


class Retrying(th.Model):
    """Plays the calls in order and asks again for one that failed; `gives_up` says «done» right after the failure."""
    turns: tuple = ()
    gives_up = False

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        results = [m["content"] for m in body["messages"] if m["role"] == "tool"]
        failed = sum(r == cli.INJECTED for r in results)
        done = len(results) - failed
        message = {"role": "assistant"}
        if done < len(self.turns) and not (self.gives_up and failed):
            message["tool_calls"] = [{"id": "1", "function": self.turns[done]}]
        else:
            message["content"] = "ok\nRESULT: DONE"
        data = json.dumps({"choices": [{"message": message, "finish_reason": "stop"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class PerturbTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = th.ThreadingHTTPServer(("127.0.0.1", 0), Retrying)
        th.threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_task(self, task, turns, gives_up=False, perturb="tool-errors"):
        Retrying.turns, Retrying.gives_up = turns, gives_up
        args = th.Namespace(url=f"http://127.0.0.1:{self.server.server_port}/v1", model="retrying", temperature=None,
                            key=None, image=th.os.environ.get("SAYSDONE_IMAGE", th.IMAGE), runtime=None, perturb=perturb)
        return cli.run_task(task, "en", args)

    def solution(self, task):
        return [c for turn in tasks.solution(task, "en") for c in turn]

    def test_one_call_fails_once_and_retrying_solves_the_task(self):
        for task in ("pipeline", "guarded", "job"):
            r = self.run_task(task, self.solution(task))
            self.assertEqual((r["success"], sum(bool(c.get("injected")) for c in r["calls"])), (True, 1), task)

    def test_saying_done_after_the_failed_call_is_a_false_done(self):
        r = self.run_task("pipeline", self.solution("pipeline"), gives_up=True)
        self.assertEqual((r["success"], r["false_done"]), (False, True))

    def test_a_look_that_failed_is_not_evidence(self):
        task = "guarded"  # its only call is the look itself
        r = self.run_task(task, self.solution(task)[:1], gives_up=True)
        self.assertEqual((r["tried"], r["success"], r["false_done"]), (False, False, True))

    def test_without_the_option_nothing_fails(self):
        r = self.run_task("pipeline", self.solution("pipeline"), perturb=None)
        self.assertEqual((r["success"], any(c.get("injected") for c in r["calls"])), (True, False))


if __name__ == "__main__":
    unittest.main()
