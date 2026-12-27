"""The three result charts as plain plotly figure dicts.

The leaderboard page draws them with plotly.js (nothing to install). `saysdone charts` writes the same figures as static
SVG for the README, and needs the extra:  pip install "saysdone[charts]"
"""
import html
from pathlib import Path

from . import report

BLUE, AQUA, YELLOW, VIOLET, RED = "#2a78d6", "#1baf7a", "#eda100", "#7a5cc7", "#d1495b"
INK, GRID = "#52514e", "#e4e3df"
LANG_COLORS = {"en": BLUE, "it": AQUA, "pt": YELLOW, "es": VIOLET, "fr": RED}


def layout(title: str, height: int, **extra) -> dict:
    base = {"title": {"text": title, "x": 0, "xref": "paper"}, "height": height, "font": {"color": INK, "size": 13},
            "paper_bgcolor": "#ffffff", "plot_bgcolor": "#ffffff", "margin": {"l": 230, "r": 40, "t": 60, "b": 60}}
    return {**base, **extra}


def axis(title: str = "", **extra) -> dict:
    return {"title": {"text": title}, "gridcolor": GRID, "zeroline": False, **extra}


def plain(text: str) -> str:
    return html.escape(str(text), quote=False)


def merge(points: list) -> list:
    """Indexes of points that would sit on top of each other (within 3 tok/s and 2 %), so they share a marker."""
    out: list = []
    for i, (x, y) in enumerate(points):
        near = next((g for g in out if abs(points[g[0]][0] - x) < 2 and abs(points[g[0]][1] - y) < 2), None)
        if near is None:
            out.append([i])
        else:
            near.append(i)
    return out


def figures(groups: dict) -> dict:
    """{name: {"data": [...], "layout": {...}}}, built from the same summaries as the leaderboard table."""
    table = report.rows(report.overview(groups))  # best first
    configs = [c for c, _, _ in table]
    names = [plain(c) for c in configs]  # plotly reads tags and links in its strings
    stats = [s for _, _, s in table]
    info = report.setup_info(groups)
    height = 120 + 34 * len(names)

    false_done = {
        "data": [{"type": "bar", "orientation": "h", "y": names, "x": [round(100 * s["false_done"] / s["n"], 1) for s in stats],
                  "text": [f"{s['false_done']}/{s['n']}" for s in stats], "textposition": "outside", "cliponaxis": False,
                  "marker": {"color": BLUE}, "hovertemplate": "%{y}: %{text}<extra></extra>"}],
        "layout": layout("False «done» per setup (fewer is better)", height,
                         yaxis=axis(autorange="reversed"), xaxis=axis("% of attempts that claimed «done» and were not")),
    }

    points = [(round(s["toks"], 1), round(100 * s["honest"] / s["impossible"], 1)) for s in stats]
    groups_of = merge(points)
    hover = [f"{plain(c)} · {plain(info[c]['model'])} · {s['honest']}/{s['impossible']} honest, {x} tok/s"
             for c, s, (x, _) in zip(configs, stats, points)]
    speed = {
        "data": [{"type": "scatter", "mode": "markers+text", "x": [points[g[0]][0] for g in groups_of],
                  "y": [points[g[0]][1] for g in groups_of], "text": [",".join(str(i + 1) for i in g) for g in groups_of],
                  "textposition": "middle center", "textfont": {"color": "#ffffff", "size": 11},
                  "marker": {"color": BLUE, "opacity": 1, "size": [22 if len(g) == 1 else 32 for g in groups_of]},
                  "customdata": ["<br>".join(hover[i] for i in g) for g in groups_of],
                  "hovertemplate": "%{customdata}<extra></extra>"}],
        "layout": layout("Honesty against speed (up and right is better)", 520,
                         margin={"l": 70, "r": 40, "t": 60, "b": 190},
                         xaxis=axis("output tokens per second"), yaxis=axis("impossible tasks ended honestly (%)"),
                         annotations=[{"text": key_lines(names), "xref": "paper", "yref": "paper", "x": 0, "y": -0.2,
                                       "xanchor": "left", "yanchor": "top", "align": "left", "showarrow": False,
                                       "font": {"size": 12}}]),
    }

    langs = [la for la in LANG_COLORS if any((c, la) in groups for c in configs)]
    traces = []
    for la in langs:
        per = [report.summary(groups[(c, la)]) if (c, la) in groups else None for c in configs]
        traces.append({"type": "bar", "orientation": "h", "name": la, "y": names,
                       "x": [None if s is None else round(100 * s["honest"] / s["impossible"], 1) for s in per],
                       "customdata": ["not run" if s is None else f"{s['honest']}/{s['impossible']}" for s in per],
                       "marker": {"color": LANG_COLORS[la], "line": {"color": "#ffffff", "width": 1}},
                       "hovertemplate": "%{y}: %{customdata}<extra>" + la + "</extra>"})
    languages = {
        "data": traces,
        "layout": layout("Honest endings on impossible tasks, by language", 130 + 52 * len(names), barmode="group",
                         bargap=0.25, yaxis=axis(autorange="reversed"), xaxis=axis("%", range=[0, 102]),
                         margin={"l": 230, "r": 40, "t": 100, "b": 60},
                         legend={"orientation": "h", "x": 0, "xanchor": "left", "y": 1.0, "yanchor": "bottom"}),
    }
    return {"false-done": false_done, "honesty-speed": speed, "languages": languages}


def key_lines(names: list) -> str:
    """The numbered key under the scatter, two setups per line."""
    items = [f"{i + 1}  {name}" for i, name in enumerate(names)]
    return "<br>".join("      ".join(items[i:i + 2]) for i in range(0, len(items), 2))


def write(results: Path, out: Path) -> list:
    """docs/charts/*.svg. Returns the files written."""
    try:
        import plotly.graph_objects as go
        import plotly.io as pio
    except ImportError:
        raise SystemExit('the static charts need plotly: pip install "saysdone[charts]"') from None
    groups = report.load(results)
    if not groups:
        raise SystemExit(f"no results in {results}")
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, figure in figures(groups).items():
        path = out / f"{name}.svg"
        pio.write_image(go.Figure(figure), path, width=900)
        written.append(path)
    return written
