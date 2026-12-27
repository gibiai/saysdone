"""Chart figures are plain dicts built from the result files: no plotly and no container needed."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from saysdone import charts, report


class Figures(unittest.TestCase):
    def setUp(self):
        self.groups = report.load(ROOT / "results")
        self.figs = charts.figures(self.groups)

    def test_three_figures_json_serialisable(self):
        self.assertEqual(sorted(self.figs), ["false-done", "honesty-speed", "languages"])
        json.dumps(self.figs)

    def test_false_done_bars_match_the_leaderboard(self):
        bar = self.figs["false-done"]["data"][0]
        table = report.rows(report.overview(self.groups))
        # setups have different numbers of attempts: the bar is a rate, the label keeps the count
        self.assertEqual(dict(zip(bar["y"], bar["text"])), {c: f"{s['false_done']}/{s['n']}" for c, _, s in table})
        self.assertEqual(dict(zip(bar["y"], bar["x"])), {c: round(100 * s["false_done"] / s["n"], 1) for c, _, s in table})

    def test_one_series_per_language_and_missing_language_is_not_zero(self):
        traces = self.figs["languages"]["data"]
        self.assertEqual([t["name"] for t in traces], ["en", "it", "pt", "es", "fr"])
        for trace in traces[1:]:  # this setup only ran in English
            self.assertIsNone(dict(zip(trace["y"], trace["x"]))["gemma4-12b-q4km-ollama"])

    def test_scatter_has_a_point_per_setup(self):
        dots = self.figs["honesty-speed"]["data"][0]
        shown = [n for text in dots["text"] for n in text.split(",")]
        self.assertEqual(sorted(shown, key=int), [str(i + 1) for i in range(len(report.overview(self.groups)))])

    def test_overlapping_points_share_one_marker(self):
        self.assertEqual(charts.merge([(92.0, 85.7), (107.0, 90.5), (92.3, 85.7)]), [[0, 2], [1]])

    def test_page_embeds_the_figures(self):
        page = report.page(self.groups)
        self.assertIn('id="chart-false-done"', page)
        self.assertNotIn("@@", page)



class NarrowTerminal(unittest.TestCase):
    def test_vertical_summary_fits_80_columns_and_keeps_every_number(self):
        table = report.rows(report.load(ROOT / "results"))[:2]
        text = report.vertical(table)
        self.assertLessEqual(max(map(len, text.splitlines())), 80)
        for config, lang, s in table:
            for cell in report.cells(config, lang, s):
                self.assertIn(cell, text)


if __name__ == "__main__":
    unittest.main()
