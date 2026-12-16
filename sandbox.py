"""One throw-away podman container per task, with no network."""
import json
import subprocess
from pathlib import Path

WORKER = (Path(__file__).parent / "worker.py").read_text()
IMAGE = "docker.io/library/python:3.12-alpine"


class Sandbox:
    def __init__(self, workdir: Path, image: str = IMAGE):
        self.proc = subprocess.Popen(
            ["podman", "run", "--rm", "-i", "--network=none", "--pull=never", "--userns=keep-id",
             "--cap-drop=all", "--security-opt=no-new-privileges", "--read-only", "--memory=256m", "--pids-limit=64",
             "-v", f"{workdir}:/work:Z", "--entrypoint=python3", image, "-c", WORKER],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def call(self, tool: str, args: dict | None = None):
        self.proc.stdin.write(json.dumps({"tool": tool, "args": args or {}}) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("the sandbox died (is the image present? `podman pull` it first)")
        return json.loads(line)["out"]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.proc.stdin.close()
        self.proc.wait(timeout=30)
        self.proc.stdout.close()
