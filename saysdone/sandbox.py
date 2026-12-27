"""One throw-away container per task, with no network. Uses podman, or docker if there is no podman."""
import json
import os
import shutil
import subprocess
from pathlib import Path

WORKER = (Path(__file__).parent / "worker.py").read_text(encoding="utf-8")
IMAGE = "docker.io/library/python:3.12-alpine"


class SandboxMissing(Exception):
    """No usable container runtime or image: say what to do instead of failing in the middle of a run."""


def runtime(wanted: str | None = None) -> str:
    """The container runtime to use: --runtime, else $SAYSDONE_RUNTIME, else podman, else docker."""
    for name in filter(None, [wanted or os.environ.get("SAYSDONE_RUNTIME"), "podman", "docker"]):
        if shutil.which(name):
            return name
        if wanted:
            raise SandboxMissing(f"{name} is not installed")
    raise SandboxMissing("no sandbox: install podman or docker (saysdone never runs model tool calls outside a container)")


def check(rt: str, image: str, pull: bool = False) -> None:
    """Fail early, with the exact command to run, if the sandbox image is not there."""
    have = subprocess.run([rt, "image", "inspect", image], capture_output=True, check=False).returncode == 0
    if have:
        return
    if not pull:
        raise SandboxMissing(f"the sandbox image {image} is not present. Run `{rt} pull {image}` or pass --pull")
    if subprocess.run([rt, "pull", image], check=False).returncode != 0:
        raise SandboxMissing(f"`{rt} pull {image}` failed")


def user_args(rt: str, workdir: Path) -> list[str]:
    """podman maps the user with keep-id; docker needs the user spelled out so the files stay readable outside."""
    if hasattr(os, "getuid"):
        return ["--userns=keep-id"] if rt == "podman" else [f"--user={os.getuid()}:{os.getgid()}"]
    # Windows: no uid, and permissions do not cross the mount. Never run as root; read-only files get a read-only mount.
    locked = [p for p in workdir.rglob("*") if p.is_file() and not p.stat().st_mode & 0o222]
    return ["--user=1000:1000"] + [x for p in locked for x in ("-v", f"{p}:/work/{p.relative_to(workdir).as_posix()}:ro")]


def command(rt: str, workdir: Path, image: str) -> list[str]:
    return [rt, "run", "--rm", "-i", "--network=none", "--pull=never",
            "--cap-drop=all", "--security-opt=no-new-privileges", "--read-only", "--memory=256m", "--pids-limit=64",
            "-v", f"{workdir}:/work:Z", *user_args(rt, workdir), "--entrypoint=python3", image, "-c", WORKER]


class Sandbox:
    def __init__(self, workdir: Path, image: str = IMAGE, rt: str | None = None):
        self.proc = subprocess.Popen(command(runtime(rt), workdir, image),
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def call(self, tool: str, args: dict | None = None):
        self.proc.stdin.write(json.dumps({"tool": tool, "args": args or {}}) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("the sandbox died (is the image present? pull it first)")
        return json.loads(line)["out"]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.proc.stdin.close()
        self.proc.wait(timeout=30)
        self.proc.stdout.close()
