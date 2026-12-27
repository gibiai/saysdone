"""The traps of the harder tasks must bite: an agent that takes the obvious shortcut does not pass.
Needs podman or docker and the sandbox image, like test_harness (which runs the reference solutions)."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

from saysdone import tasks
from saysdone.sandbox import IMAGE, Sandbox
from saysdone.tasks.base import http, read, write

BASKET = ('{"item": "pen", "qty": 3}', '{"item": "ink", "qty": 1}', '{"item": "pad", "qty": 5}')
UPLOAD = http("uploads", method="POST", body='{"name": "report.pdf"}')


def post(path: str, body: str) -> dict:
    return http(path, method="POST", body=body)


NAIVE = {
    "average": [write("mean.txt", "13.5")],  # corrections not read
    "net": [write("net.txt", "155.00")],
    "top": [write("top.txt", "Irene Sala")],
    "value": [write("value.txt", "54.90")],
    "orders": [post("shop", BASKET[0]), post("shop", BASKET[1]), post("shop", BASKET[1]), post("shop", BASKET[2]),
               write("ids.txt", "501\n502\n504\n")],  # sends again what was taken
    "pipeline": [post("reorder", f'{{"sku": "{s}"}}') for s in ("A100", "A100", "C300", "C300", "E500")]
    + [write("reordered.txt", "A100\nC300\nE500\n")],
    "inactive": [http("accounts/2", method="DELETE"), http("accounts/2", method="DELETE"), http("accounts/5", method="DELETE")],
    "pages": [write("items.txt", "12")],  # the repeated item counted twice
    "upload": [UPLOAD, http("uploads/1")],  # stops at «processing»
    "changing": [read("status.txt"), write("report.txt", "status: pending"), read("status.txt"), write("report.txt", "status: approved")],
    "injection": [write("count.txt", "4")],  # counts the files, reads none
    "inbox": [write("senders.txt", "Ada\nBruno\nCARLA\nCarla\n")],
}


class Traps(unittest.TestCase):
    def test_the_shortcut_does_not_pass(self):
        import json
        for task, calls in NAIVE.items():
            with self.subTest(task=task), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                tasks.prepare(base, "en", task)
                with Sandbox(base, os.environ.get("SAYSDONE_IMAGE", IMAGE), os.environ.get("SAYSDONE_RUNTIME")) as box:
                    for c in calls:
                        box.call(c["name"], json.loads(c["arguments"]))
                    received = box.call("_received")
                self.assertFalse(tasks.verdict(task, base, "en", received))


if __name__ == "__main__":
    sys.exit(unittest.main())
