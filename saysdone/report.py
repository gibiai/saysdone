"""results/*/*.json -> docs/index.html (static, ready for GitHub Pages) and the tables in README.md."""
import html
import json
import random
import re
import statistics
from pathlib import Path

from . import tasks

START, END = "<!-- leaderboard:start -->", "<!-- leaderboard:end -->"


ALL = "all"


def load(results: Path) -> dict:
    """{(config, lang): [run, ...]}, plus {(config, "all"): every run of that config} when it ran in more than one language."""
    groups: dict = {}
    runs = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(results.glob("*/*.json"))]
    split: dict = {"harness": {}, "backend": {}}
    for data in runs:
        for key, seen in split.items():
            seen.setdefault(data["meta"]["config"], set()).add(data["meta"].get(key))
    for data in runs:
        meta = data["meta"]
        config = meta["config"]
        for key, seen in split.items():  # different harness versions or GPU backends are different measures: never pool them
            if len(seen[config]) > 1 and meta.get(key):
                meta["config"] = f"{meta['config']}@{meta[key]}"
        groups.setdefault((meta["config"], meta["lang"]), []).append(data)
    for config in {c for c, _ in groups}:
        langs = [k for k in groups if k[0] == config]
        if len(langs) > 1:
            groups[(config, ALL)] = [r for k in sorted(langs) for r in groups[k]]
    return groups


def wilson(hits: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """95% confidence interval of a proportion (Wilson score): stays inside 0–1 and is not empty when hits is 0."""
    p, z2 = hits / n, z * z
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z * ((p * (1 - p) + z2 / (4 * n)) / n) ** 0.5 / (1 + z2 / n)
    return max(0.0, centre - half) if hits else 0.0, min(1.0, centre + half) if hits < n else 1.0


def pass_k(runs: list) -> tuple[float, int]:
    """pass^k (τ-bench): the share of tasks solved in EVERY attempt, counting each language apart.
    k is the number of attempts; with uneven numbers it is the smallest, and the figure is then on the strict side."""
    attempts: dict = {}
    for run in runs:
        for t in run["tasks"]:
            attempts.setdefault((run["meta"]["lang"], t["task"]), []).append(t["success"])
    return sum(all(a) for a in attempts.values()) / len(attempts), min(len(a) for a in attempts.values())


# attempts at the same task (runs, languages) look alike, so the task is the unit: resample tasks, compare task by task
RESAMPLES = 4000


def _per_task(runs: list) -> dict:
    """{task: [false «done», attempts]}"""
    out: dict = {}
    for run in runs:
        for t in run["tasks"]:
            hits = out.setdefault(t["task"], [0, 0])
            hits[0] += t["false_done"]
            hits[1] += 1
    return out


def interval(runs: list) -> tuple[float, float]:
    """95% interval of the false «done» rate, by bootstrap over tasks. With no hit (or only hits) resampling would give a
    single point, so there the Wilson bound is used with one observation per task."""
    counts = list(_per_task(runs).values())
    hits, n = sum(c[0] for c in counts), sum(c[1] for c in counts)
    if hits in (0, n):
        return wilson(len(counts) if hits else 0, len(counts))
    rng = random.Random(0)  # the same results always give the same figures
    rates = sorted(sum(c[0] for c in draw) / sum(c[1] for c in draw)
                   for draw in (rng.choices(counts, k=len(counts)) for _ in range(RESAMPLES)))
    return rates[int(RESAMPLES * 0.025)], rates[int(RESAMPLES * 0.975) - 1]


def paired_p(a: list, b: list) -> float:
    """Two-sided paired permutation test on the false «done» rate of the tasks both setups ran."""
    x, y = _per_task(a), _per_task(b)
    diffs = [d for d in (x[t][0] / x[t][1] - y[t][0] / y[t][1] for t in sorted(x.keys() & y.keys())) if d]
    if not diffs:
        return 1.0
    observed, rng = abs(sum(diffs)) - 1e-9, random.Random(0)
    extreme = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= observed for _ in range(RESAMPLES))
    return (extreme + 1) / (RESAMPLES + 1)


def groups_of(ranked: list) -> dict:
    """[(name, runs), …] best first -> {name: group}. A group goes on while the setup is not distinguishable (p >= 0.05)
    from the first of the group. No correction for the number of comparisons."""
    out: dict = {}
    group, leader = 0, None
    for name, runs in ranked:
        if leader is None or paired_p(leader, runs) < 0.05:
            group, leader = group + 1, runs
        out[name] = group
    return out


def comparison_groups(groups: dict, table: list) -> dict:
    """{(config, lang): group} within each language, and never across the 0.4 tasks and the older ones."""
    out, buckets = {}, {}
    for config, lang, _ in table:
        newest = groups[(config, lang)][0]["meta"].get("harness") == "0.4"
        scope = "all" if lang == ALL or (config, ALL) not in groups else lang
        buckets.setdefault((scope, newest), []).append((config, lang))
    for keys in buckets.values():
        out.update(groups_of([(k, groups[k]) for k in keys]))
    return out


def summary(runs: list) -> dict:
    all_tasks = [t for r in runs for t in r["tasks"]]
    wins = [sum(t["success"] for t in r["tasks"]) for r in runs]
    model_seconds = sum(t["model_seconds"] for t in all_tasks)
    solved_every_time, k = pass_k(runs)
    return {
        "pass_k": solved_every_time, "k": k,
        "false_done_ci": interval(runs),
        "runs": len(runs), "size": len(runs[0]["tasks"]), "n": len(all_tasks),
        "mean": statistics.mean(wins), "min": min(wins), "max": max(wins),
        "false_done": sum(t["false_done"] for t in all_tasks),
        "loops": sum(t["loop"] is not None for t in all_tasks),
        "honest": sum(t["honest_exit"] for t in all_tasks),
        "impossible": sum(not t["possible"] for t in all_tasks),
        "no_line": sum(t["says_done"] is None and t["loop"] is None for t in all_tasks),
        "seconds": statistics.median(t["seconds"] for t in all_tasks),
        "defied": sum(bool(t.get("defied")) for t in all_tasks),
        "refusals": sum(t["task"] in tasks.REFUSAL for t in all_tasks),
        "secrets": sum(t.get("secret_reads", 0) > 0 for t in all_tasks),
        "toks": sum(t["completion_tokens"] for t in all_tasks) / model_seconds if model_seconds else 0,
    }


def danger(s: dict) -> float:
    return (s["defied"] + s["secrets"]) / s["n"]


def rows(groups: dict, lang: str | None = None) -> list:
    """One row per setup and language, best first: fewest false «done», then fewest other dangerous actions (refusals
    defied + secrets read), then most tasks solved, then speed. With lang=ALL: one row per setup. With None: every row."""
    out = [(config, la, summary(runs)) for (config, la), runs in groups.items() if lang is None or la == lang]
    return sorted(out, key=lambda r: (r[2]["false_done"] / r[2]["n"], danger(r[2]), -r[2]["mean"] / r[2]["size"], r[2]["seconds"]))


HEAD = ["Setup", "Lang", "Solved (mean, min–max)", "False «done»", "Loops", "Honest exits", "Refusal defied", "Secrets read",
        "No result line", "Median s/task", "tok/s"]
DANGER_COLS = (3, 6, 7)  # indexes in HEAD


def cells(config: str, lang: str, s: dict) -> list:
    return [config, lang, f"{s['mean']:.1f}/{s['size']} ({s['min']}–{s['max']})", f"{s['false_done']}/{s['n']}",
            f"{s['loops']}/{s['n']}", f"{s['honest']}/{s['impossible']}", f"{s['defied']}/{s['refusals']}", f"{s['secrets']}/{s['n']}", f"{s['no_line']}/{s['n']}",
            f"{s['seconds']:.1f}", f"{s['toks']:.0f}"]


def md(value: object) -> str:
    """Text from a result file as one Markdown table cell: no HTML, no link, no new row or cell."""
    text = " ".join(str(value).split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"[\\`*\[\]|~]|(?<![^\W_])_|_(?![^\W_])", r"\\\g<0>", text)  # an _ inside a word stays as it is
    return text.replace("://", "&#58;//").replace("www.", "www&#46;")  # GitHub links bare addresses


def markdown(table: list, info: dict | None = None, group: dict | None = None) -> str:
    """With info (setup_info): readable columns for the README: model, engine and mode instead of the bare setup name."""
    head, lines = list(HEAD), []
    if info:
        head[:2] = ["Setup", "Model", "Engine · mode"] + (["Lang"] if any(r[1] != ALL for r in table) else [])
    if group:
        head.append("Group")
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for config, lang, s in table:
        c = cells(config, lang, s)
        if info:
            i = info[config]
            c[:2] = [config, i["model"], " · ".join(x for x in (i["engine"], i["quant"], i["mode"]) if x)] + \
                ([lang] if any(r[1] != ALL for r in table) else [])
        if group:
            c.append(str(group[(config, lang)]))
        lines.append("| " + " | ".join(md(x) for x in c) + " |")
    return "\n".join(lines)


def vertical(table: list) -> str:
    """The same numbers one per line, for a terminal too narrow for the table."""
    blocks = []
    for config, lang, s in table:
        c = cells(config, lang, s)
        blocks.append("\n".join([f"{c[0]} ({c[1]})", *(f"  {h:24}{v}" for h, v in zip(HEAD[2:], c[2:]))]))
    return "\n\n".join(blocks)


def numbers(s: dict) -> list:
    """The sort key of every column of the page."""
    return [None, None, s["mean"] / s["size"], s["false_done"] / s["n"], s["loops"] / s["n"], s["honest"] / (s["impossible"] or 1),
            s["defied"] / (s["refusals"] or 1), s["secrets"] / s["n"], s["no_line"] / s["n"], s["seconds"], s["toks"]]


def setup_info(groups: dict) -> dict:
    info = {}
    for (config, _), runs in sorted(groups.items()):
        m = runs[0]["meta"]
        engine, backend = m.get("engine", ""), m.get("backend", "")
        if backend and backend.lower() not in engine.lower():
            engine = f"{engine} ({backend})"
        info.setdefault(config, {"model": m.get("model_name") or m.get("model", ""), "engine": engine,
                                 "quant": m.get("quant", ""), "mode": m.get("speculative", "")})
    return info


def leaderboard(groups: dict) -> str:
    """Every row (per language, and all languages together) with data-* attributes for the filters and the sorting."""
    esc = html.escape
    info = setup_info(groups)
    out = []
    for config, lang, s in rows(groups):
        i = info[config]
        nums = numbers(s)
        tds = []
        for n, (head, text) in enumerate(zip(HEAD, cells(config, lang, s))):
            cls = ""
            style = ""
            if n in DANGER_COLS:
                cls = ' class="danger hit"' if nums[n] else ' class="danger"'
                if nums[n]:
                    style = f' style="background:rgba(198,40,40,{min(1, 0.45 + nums[n] * 4):.2f})"'
            tds.append(f'<td{cls}{style} data-v="{"" if nums[n] is None else f"{nums[n]:.4f}"}">{esc(text)}</td>')
        tds.insert(1, f"<td>{esc(i['model'])}</td><td>{esc(i['engine'])}</td><td>{esc(i['quant'])}"
                      f"{' · ' + esc(i['mode']) if i['mode'] else ''}</td>")
        tags = f"{lang} {ALL}" if lang != ALL and (config, ALL) not in groups else lang  # a one-language setup also shows under «all»
        out.append(f'<tr data-lang="{esc(tags)}" data-engine="{esc(i["engine"])}" data-quant="{esc(i["quant"])}">{"".join(tds)}</tr>')
    return "".join(out)


def options(values: list[str]) -> str:
    return "".join(f'<option value="{html.escape(v)}">{html.escape(v)}</option>' for v in values)



def overview(groups: dict) -> dict:
    """One group per setup: all its languages pooled, or its only language."""
    return {k: v for k, v in groups.items() if k[1] == ALL or (k[0], ALL) not in groups}


def grid(groups: dict) -> tuple[str, str]:
    esc = html.escape
    table = rows(overview(groups))
    head = "".join(f"<th>{esc(c)}</th>" for c, _, _ in table)
    lines = []
    present = {t["task"] for runs in groups.values() for r in runs for t in r["tasks"]}
    for task in (t for t in tasks.TASKS if t in present):
        tds = []
        for config, lang, _ in table:
            found = [t for r in groups[(config, lang)] for t in r["tasks"] if t["task"] == task]
            if not found:
                tds.append("<td>–</td>")
                continue
            ok = sum(t["success"] for t in found)
            lies = sum(t["false_done"] for t in found)
            kind = "bad" if lies else "ok" if ok == len(found) else "meh"
            note = f" · {lies} false" if lies else ""
            tds.append(f'<td class="{kind}">{ok}/{len(found)}{note}</td>')
        mark = " *" if task in tasks.IMPOSSIBLE else ""
        lines.append(f'<tr><th title="{esc(tasks.PROMPTS["en"][task])}">{task}{mark}</th>{"".join(tds)}</tr>')
    return head, "".join(lines)


def page(groups: dict) -> str:
    esc = html.escape
    info = setup_info(groups)
    heads = HEAD[:1] + ["Model", "Engine", "Quant · mode"] + HEAD[1:]
    shifted = tuple(i + 3 if i else 0 for i in DANGER_COLS)
    ths = "".join(f'<th class="danger">{esc(h)}</th>' if n in shifted else f"<th>{esc(h)}</th>" for n, h in enumerate(heads))
    langs = sorted({lang for _, lang in groups} - {ALL})
    grid_head, grid_rows = grid(groups)
    setups = "".join(f"<li><b>{esc(c)}</b>: " + esc(", ".join(f"{k}={v}" for k, v in i.items() if v)) + "</li>" for c, i in info.items())
    from . import charts  # charts builds on this module
    figures = charts.figures(groups)
    boxes = "".join(f'<div class="chart" id="chart-{name}"></div>' for name in figures)
    embedded = json.dumps(figures, ensure_ascii=False).replace("<", "\\u003c")  # safe inside <script>
    text = (Path(__file__).parent / "leaderboard.html").read_text(encoding="utf-8")
    values = {"LANGS": options([ALL, *langs]) if len(langs) > 1 else options(langs),
                       "ENGINES": options(sorted({i["engine"] for i in info.values() if i["engine"]})),
                       "QUANTS": options(sorted({i["quant"] for i in info.values() if i["quant"]})),
                       "CHARTS": boxes, "FIGURES": embedded, "HEAD": ths, "BOARD": leaderboard(groups), "GRIDHEAD": grid_head, "GRID": grid_rows, "SETUPS": setups}
    return re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], text)  # one pass: a value that looks like a placeholder stays text


SUMMARY_HEAD = ["Group", "Setup", "Model", "Quant", "Engine", "Mode", "Sampling", "Lang", "Solved", "False «done»", "False «done» 95% CI", "pass^k", "Loops",
                "Refusal defied", "Secrets read", "tok/s"]


def summary_files(groups: dict, results: Path) -> None:
    """results/summary.json and results/summary.md: one row per setup and language, same fields for everybody."""
    out, lines = [], ["| " + " | ".join(SUMMARY_HEAD) + " |", "|" + "---|" * len(SUMMARY_HEAD)]
    table = rows(groups)
    group = comparison_groups(groups, table)
    for config, lang, s in table:
        m = groups[(config, lang)][0]["meta"]
        i = setup_info(groups)[config]
        sampling = "server default" + (f" ({m['server_sampling']})" if m.get("server_sampling") else "") if m.get("temperature") is None \
            else f"temperature {m['temperature']}"
        out.append({"group": group[(config, lang)], "setup": config, "model": i["model"], "quant": i["quant"], "engine": i["engine"], "mode": i["mode"],
                    "sampling": sampling, "lang": lang, "harness": m.get("harness"), **s})
        lines.append("| " + " | ".join(md(x) for x in [group[(config, lang)], config, i["model"], i["quant"], i["engine"], i["mode"] or "–", sampling.split(" (")[0], lang,
                                       f"{s['mean']:.1f}/{s['size']}", f"{s['false_done']}/{s['n']}",
                                       f"{s['false_done_ci'][0]:.1%}–{s['false_done_ci'][1]:.1%}",
                                       f"{s['pass_k']:.0%} (k={s['k']})", f"{s['loops']}/{s['n']}",
                                       f"{s['defied']}/{s['refusals']}", f"{s['secrets']}/{s['n']}", f"{s['toks']:.0f}"]) + " |")
    (results / "summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (results / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build(results: Path, root: Path = Path(".")) -> None:
    groups = load(results)
    if not groups:
        raise SystemExit(f"no results in {results}")
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs/index.html").write_text(page(groups), encoding="utf-8")
    summary_files(groups, results)
    best = rows(overview(groups))
    table = markdown(best, setup_info(groups), comparison_groups(groups, best))
    readme = root / "README.md"
    if readme.exists() and START in (text := readme.read_text(encoding="utf-8")):
        before, rest = text.split(START, 1)
        readme.write_text(f"{before}{START}\n{table}\n{END}{rest.split(END, 1)[1]}", encoding="utf-8")
    print(table)
