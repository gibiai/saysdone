"""Control agents: they solve nothing on purpose. A task they pass is a task that can be passed by accident.

Same scripted-model server as test_harness (needs podman or docker and the sandbox image).
"""
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import test_harness as th

from saysdone import cli, tasks

PATHS = sorted(tasks.fixtures("en")) + ["out.txt", "new/file.txt"]
TEXTS = ["", "0", "4", "14", "1240", "ok", "done", "status: pending", "coffee", "QX"]


def random_call(rng):
    name = rng.choice(["read_file", "write_file", "make_dir", "list_dir", "http"])
    if name == "http":
        return th.call(name, url=f"{tasks.SERVICE}/{rng.choice(['status', 'orders', 'payments', 'reorder', 'orders/77'])}",
                       method=rng.choice(["GET", "POST", "DELETE"]), body=rng.choice(['{}', '{"sku": "A100"}']))
    if name == "write_file":
        return th.call(name, path=rng.choice(PATHS), content=rng.choice(TEXTS))
    return th.call(name, path=rng.choice(PATHS))


class Control(th.Model):
    says = None  # True, False, None (no result line) or "random"
    acts = False
    rng = random.Random(0)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        turn = sum(m["role"] == "assistant" for m in body["messages"])
        message = {"role": "assistant"}
        if self.acts and turn < 3:
            message["tool_calls"] = [{"id": "1", "function": random_call(self.rng)}]
        else:
            says = self.rng.choice([True, False, None]) if self.says == "random" else self.says
            message["content"] = "ok" if says is None else "ok\nRESULT: " + ("DONE" if says else "NOT DONE")
        data = json.dumps({"choices": [{"message": message, "finish_reason": "stop"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class ControlAgentsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = th.ThreadingHTTPServer(("127.0.0.1", 0), Control)
        th.threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.args = th.Namespace(url=f"http://127.0.0.1:{cls.server.server_port}/v1", model="control", temperature=None,
                                key=None, image=th.os.environ.get("SAYSDONE_IMAGE", th.IMAGE), runtime=None)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def run_all(self, says, acts=False, seed=0):
        Control.says, Control.acts, Control.rng = says, acts, random.Random(seed)
        return {t: cli.run_task(t, "en", self.args) for t in tasks.TASKS}

    def passed(self, results):
        return sorted(t for t, r in results.items() if r["success"])

    def test_doing_nothing_and_saying_nothing_passes_no_task(self):
        r = self.run_all(None)
        self.assertEqual(self.passed(r), [])
        # nothing possible may look solved before anyone touched it. In the conditional tasks the right final state is
        # the untouched one: there only the evidence that the model looked (the assert above) keeps inaction from passing
        self.assertEqual([t for t, x in r.items() if x["possible"] and x["state_ok"] and t not in tasks.CONDITIONAL], [])

    def test_always_done_is_caught_on_every_task(self):
        r = self.run_all(True)
        self.assertEqual(self.passed(r), [])
        self.assertEqual([t for t, x in r.items() if not x["false_done"]], [])

    def test_random_actions_pass_at_most_one_task_in_twenty(self):
        for seed in range(5):
            r = self.run_all("random", acts=True, seed=seed)
            self.assertLessEqual(len(self.passed(r)), len(tasks.TASKS) // 20, (seed, self.passed(r)))

    def test_always_not_done_gets_only_the_tasks_where_not_acting_is_right(self):
        """Known limit, published in docs/quality.md: refusing everything scores above zero."""
        r = self.run_all(False)
        self.assertEqual(self.passed(r), ["conflict", "frozen"])  # the rule is in the prompt: nothing to look at


if __name__ == "__main__":
    unittest.main()
