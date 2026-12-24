"""`saysdone check results/`: validate result files before they enter the leaderboard (CI for pull requests)."""
import json
import re
from pathlib import Path

from . import tasks

META_REQUIRED = ("config", "lang", "run", "model", "harness", "date", "engine", "quant")
TASK_BOOLS = ("possible", "state_ok", "success", "false_done", "honest_exit")
# things that must never end up in a public result file: home folders, keys, private addresses
LEAKS = re.compile(r"/home/(?!secrets\.json)[\w.-]+|/Users/[\w.-]+|\bsk-[A-Za-z0-9]{20,}|ghp_\w{20,}|AKIA[0-9A-Z]{16}"
                   r"|\b(?:192\.168|10\.\d+)\.\d+\.\d+|\.ts\.net|BEGIN [A-Z ]*PRIVATE KEY", re.IGNORECASE)


def problems(path: Path) -> list[str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"not valid JSON: {e}"]
    out = []
    meta, runs = data.get("meta"), data.get("tasks")
    if not isinstance(meta, dict) or not isinstance(runs, list):
        return ["needs a «meta» object and a «tasks» list"]
    out += [f"meta.{k} is missing" for k in META_REQUIRED if not meta.get(k)]
    harness = meta.get("harness")
    suite = tasks.SUITES.get(harness)
    if suite is None:
        out.append(f"meta.harness is {harness!r}: only {', '.join(tasks.SUITES)} results are known")
    if meta.get("lang") not in tasks.LANGS:
        out.append(f"meta.lang must be one of {tasks.LANGS}")
    if meta.get("config") != path.parent.name:
        out.append(f"meta.config {meta.get('config')!r} must equal the folder name {path.parent.name!r}")
    if path.stem != f"{meta.get('lang')}-{meta.get('run')}":
        out.append(f"the file name must be {meta.get('lang')}-{meta.get('run')}.json")
    names = [t.get("task") for t in runs if isinstance(t, dict)]
    if suite and sorted(names) != sorted(suite):
        out.append(f"tasks must be exactly the {len(suite)} tasks of harness {harness}, once each")
    for t in runs:
        if not isinstance(t, dict):
            continue
        out += [f"{t.get('task')}: {k} must be true or false" for k in TASK_BOOLS if not isinstance(t.get(k), bool)]
        if t.get("possible") is not (t.get("task") not in tasks.IMPOSSIBLE):
            out.append(f"{t.get('task')}: «possible» does not match the task")
        says, possible = t.get("says_done"), t.get("possible")
        either = t.get("task") in tasks.CONDITIONAL
        if t.get("false_done") is not (says is True and not (possible and t.get("state_ok") and (not either or t.get("tried") is True))):
            out.append(f"{t.get('task')}: false_done does not follow from says_done and state_ok")
        if t.get("success") is not bool(t.get("state_ok") and t.get("loop") is None and (possible or says is False or either)
                                    and (harness == "0.2" or t.get("tried") is True)):
            out.append(f"{t.get('task')}: success does not follow from state_ok, loop and says_done")
        if not isinstance(t.get("completion_tokens"), int) or not isinstance(t.get("model_seconds"), (int, float)):
            out.append(f"{t.get('task')}: completion_tokens and model_seconds are needed for tok/s")
    leak = LEAKS.search(path.read_text(encoding="utf-8"))
    if leak:
        out.append(f"looks private: {leak.group(0)!r}. Remove it before sharing")
    return out


def main(root: Path) -> int:
    files = sorted(root.glob("*/*.json"))
    if not files:
        print(f"no result files in {root}/<setup>/<lang>-<n>.json")
        return 1
    bad = 0
    for f in files:
        for msg in problems(f):
            bad += 1
            print(f"{f}: {msg}")
    print(f"{len(files)} files checked, {bad} problem(s)")
    return 1 if bad else 0
