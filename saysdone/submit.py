"""`saysdone submit NAME`: copy the run files of one setup to a clean folder, check them, explain the pull request.
It opens nothing and sends nothing."""
import shutil
from pathlib import Path

from . import check

STEPS = """
Ready: {folder} ({n} files, all checked). Nothing has been sent. To open the pull request yourself:

  gh repo fork gibiai/saysdone --clone && cd saysdone
  git checkout -b results-{name}
  cp -r {folder} results/
  python -m saysdone check results && python -m saysdone report
  git add results docs README.md && git commit -m "results: {name}"
  gh pr create --title "results: {name}" --body "Model, engine, hardware: ..."

Read the files before sending them: they hold what your model answered and the tool calls it made."""


def main(name: str, source: Path, out: Path) -> None:
    if not check.NAME.fullmatch(name) or name.strip(".") == "":
        raise SystemExit(f"{name!r} is not a setup name")
    files = sorted((source / name).glob("*.json"))
    if not files:
        raise SystemExit(f"no run files in {source / name}: run «saysdone run --config {name}» first")
    bad = [f"{f}: {msg}" for f in files for msg in check.problems(f)]
    if bad:
        raise SystemExit("\n".join(bad[:20]) + f"\n{len(bad)} problem(s): nothing prepared")
    folder = out / "results" / name
    if folder.exists():
        raise SystemExit(f"{folder} is already there: move it away first")
    folder.mkdir(parents=True)
    for f in files:
        shutil.copyfile(f, folder / f.name)
    print(STEPS.format(folder=folder.resolve(), n=len(files), name=name))
