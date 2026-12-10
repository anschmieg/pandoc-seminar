"""Regression cases for deciding whether to keep a proposed page break."""

import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

REPO = Path(__file__).resolve().parents[1]
engine = runpy.run_path(str(REPO / "scripts" / "typst"))
Layout = engine["Layout"]
improves = engine["improves"]
choose_breaks = engine["choose_breaks"]
keeps_table_layout = engine["keeps_table_layout"]
keeps_table_moves = engine["keeps_table_moves"]
fast_candidate = engine["fast_candidate"]
compile_fast = engine["compile_fast"]


def layout(anchors, pages=8, opening=3, candidate=2, groups=None):
    marked = [*anchors, (candidate, 0, "candidate", 1, 0)]
    groups = groups or {}
    return Layout({
        "pages": {"physical": pages, "counter": pages},
        "anchors": [
            {
                "key": {
                    "block": block,
                    "unit": unit,
                    "group": groups.get((block, unit), unit),
                    "kind": kind,
                    "opening": opening if kind == "candidate" else 0,
                },
                "position": {"page": page, "x": "72pt", "y": f"{y}pt"},
            }
            for block, unit, kind, page, y in marked
        ],
    })


BASE = [
    (1, 0, "end", 1, 580),
    (2, 0, "heading", 1, 620),
    (3, 0, "start", 1, 650),
    (3, 0, "end", 2, 130),
    (4, 0, "start", 2, 155),
    (4, 0, "end", 2, 500),
    (5, 1, "row", 3, 80),
    (5, 2, "row", 3, 108),
    (5, 1, "row", 4, 80),
    (5, 26, "row", 4, 108),
    (6, 0, "heading", 5, 72),
    (7, 0, "start", 5, 100),
    (7, 0, "end", 6, 110),
    (8, 0, "heading", 7, 72),
    (9, 0, "heading", 8, 72),
]
IMPROVED = [
    BASE[0],
    (2, 0, "heading", 2, 72),
    (3, 0, "start", 2, 105),
    (3, 0, "end", 2, 190),
    (4, 0, "start", 2, 215),
    (4, 0, "end", 2, 560),
    *BASE[6:],
]


class PaginationTests(unittest.TestCase):
    def test_fast_pass_retries_lead_ins_when_the_extra_break_is_rejected(self):
        baseline = layout(BASE)
        export = Mock(side_effect=[False, True])
        with tempfile.TemporaryDirectory() as directory:
            source = str(Path(directory) / "input.typ")
            output = str(Path(directory) / "output.pdf")
            with patch.dict(compile_fast.__globals__, {
                "start_trial": Mock(),
                "collect": Mock(return_value=("", "")),
                "read_layout": Mock(return_value=baseline),
                "fast_candidate": Mock(return_value=(5, [4])),
                "fast_table_candidates": Mock(return_value=[(5, [4])]),
                "fast_split_table": Mock(return_value=7),
                "export_trial": export,
                "time": Mock(monotonic=Mock(side_effect=[0, 1, 1, 1.1, 1.1, 1.1])),
            }), patch.object(subprocess, "call", return_value=0):
                self.assertEqual(compile_fast("typst", ["compile", source, output], "", []), 0)
        self.assertEqual([call.args[4] for call in export.call_args_list], [[7], []])

    def test_batch_keeps_split_table_together_after_an_earlier_page_is_removed(self):
        baseline = [
            (1, 0, "heading", 1, 72),
            (2, 1, "start", 2, 72), (2, 1, "end", 2, 110),
            (3, 1, "start", 3, 680), (3, 1, "end", 3, 700),
            (3, 2, "start", 4, 72), (3, 2, "end", 4, 110),
            (4, 0, "heading", 5, 72), (5, 0, "heading", 5, 120),
        ]
        moved = [
            baseline[0],
            (2, 1, "start", 1, 100), (2, 1, "end", 1, 138),
            (3, 1, "start", 3, 72), (3, 1, "end", 3, 92),
            (3, 2, "start", 3, 100), (3, 2, "end", 3, 138),
            (4, 0, "heading", 4, 72), (5, 0, "heading", 4, 120),
        ]
        original = layout(baseline, pages=5)
        self.assertTrue(keeps_table_moves(original, layout(moved, pages=4), {2: [1]}, 3))
        self.assertFalse(keeps_table_moves(original, layout(moved, pages=5), {2: [1]}, 3))

    def test_batch_checks_later_table_moves_after_renumbering(self):
        baseline = [
            (1, 0, "heading", 1, 72),
            (2, 1, "start", 2, 72), (2, 1, "end", 2, 110),
            (3, 0, "heading", 3, 72), (4, 0, "heading", 3, 150),
            (5, 1, "start", 4, 72), (5, 1, "end", 4, 110),
            (6, 0, "heading", 5, 72),
        ]
        moved = [
            baseline[0],
            (2, 1, "start", 1, 100), (2, 1, "end", 1, 138),
            (3, 0, "heading", 2, 72), (4, 0, "heading", 3, 72),
            (5, 1, "start", 3, 100), (5, 1, "end", 3, 138),
            (6, 0, "heading", 4, 72),
        ]
        original = layout(baseline, pages=5)
        self.assertTrue(keeps_table_moves(original, layout(moved, pages=4), {2: [1], 5: [4]}))
        shifted = [*moved[:-1], (6, 0, "heading", 4, 90)]
        self.assertFalse(keeps_table_moves(original, layout(shifted, pages=4), {2: [1], 5: [4]}))

    def test_fast_pass_prioritizes_a_lead_in_that_could_free_a_page(self):
        baseline = layout([
            (1, 0, "heading", 1, 72),
            (2, 0, "heading", 1, 150),
            (3, 1, "start", 2, 72), (3, 1, "end", 2, 110),
            (4, 0, "heading", 3, 72),
            (5, 1, "start", 4, 72), (5, 1, "end", 4, 110),
        ])
        baseline.table_leads = {3: {2}, 5: {4}}
        self.assertEqual(fast_candidate(baseline), (5, [4]))

    def test_table_lead_can_remove_a_page_without_reflowing_the_suffix(self):
        anchors = [
            (1, 0, "heading", 2, 600),
            (2, 0, "heading", 3, 72),
            (3, 1, "start", 4, 80), (3, 1, "end", 4, 100),
            (3, 2, "start", 5, 80), (3, 2, "end", 5, 100),
            (4, 0, "heading", 6, 72),
        ]
        moved = [
            anchors[0],
            (2, 0, "heading", 3, 72),
            (3, 1, "start", 3, 110), (3, 1, "end", 3, 130),
            (3, 2, "start", 4, 80), (3, 2, "end", 4, 100),
            (4, 0, "heading", 5, 72),
        ]
        original = layout(anchors, pages=6)
        self.assertTrue(keeps_table_layout(original, layout(moved, pages=5), 3, [2]))
        self.assertFalse(keeps_table_layout(original, layout(moved, pages=6), 3, [2]))
        shifted = [*moved[:-1], (4, 0, "heading", 5, 90)]
        self.assertFalse(keeps_table_layout(original, layout(shifted, pages=5), 3, [2]))

    def test_accepts_rejoining_at_table(self):
        self.assertTrue(improves(layout(BASE), layout(IMPROVED), 2, 3))

    def test_accepts_a_table_that_fits_on_its_continuation_page(self):
        before = [
            (2, 0, "heading", 1, 620),
            (3, 1, "start", 1, 650), (3, 1, "end", 1, 668),
            (3, 1, "start", 2, 72), (3, 1, "end", 2, 90),
            (3, 2, "start", 2, 105), (3, 2, "end", 2, 125),
            *BASE[6:],
        ]
        after = [
            (2, 0, "heading", 2, 72),
            (3, 1, "start", 2, 105), (3, 1, "end", 2, 123),
            (3, 2, "start", 2, 140), (3, 2, "end", 2, 160),
            *BASE[6:],
        ]
        self.assertTrue(improves(layout(before), layout(after), 2, 3))

    def test_accepts_a_split_block_without_a_heading(self):
        before = [row for row in BASE if row[0] != 2]
        after = [row for row in IMPROVED if row[0] != 2]
        self.assertTrue(improves(layout(before, candidate=3), layout(after, candidate=3), 3, 3))

    def test_cells_in_one_row_cannot_confirm_each_other(self):
        before = [row for row in BASE if row[0] <= 5 and row[1] != 26]
        after = [row for row in IMPROVED if row[0] <= 5 and row[1] != 26]
        groups = {(5, 1): 1, (5, 2): 1}
        self.assertFalse(improves(layout(before, groups=groups), layout(after, groups=groups), 2, 3))

    def test_rejects_an_extra_page(self):
        self.assertFalse(improves(layout(BASE), layout(IMPROVED, pages=9), 2, 3))

    def test_rejects_when_only_repeated_header_matches(self):
        sparse_base = [row for row in BASE if row[0] < 5 or row[1] == 1]
        sparse_trial = [row for row in IMPROVED if row[0] < 5 or row[1] == 1]
        self.assertFalse(improves(layout(sparse_base), layout(sparse_trial), 2, 3))

    def test_rejects_rejoin_beyond_window(self):
        distant_base = [row for row in BASE if row[0] != 5]
        distant_trial = [row for row in IMPROVED if row[0] != 5]
        self.assertFalse(improves(layout(distant_base), layout(distant_trial), 2, 3))

    def test_rejects_new_split_before_matching_table(self):
        split = [*IMPROVED[:4], (4, 0, "start", 2, 215), (4, 0, "end", 3, 72), *IMPROVED[6:]]
        self.assertFalse(improves(layout(BASE), layout(split), 2, 3))

    def test_rejects_movement_after_apparent_rejoin(self):
        shifted = [*IMPROVED[:-1], (9, 0, "heading", 8, 90)]
        self.assertFalse(improves(layout(BASE), layout(shifted), 2, 3))

    def test_compares_multiple_trials_with_the_accepted_breaks(self):
        baseline, first, combined = layout(BASE), layout(IMPROVED), layout(IMPROVED, pages=9)
        for document in (baseline, first, combined):
            document.openings[6] = 7
        probe = Mock(side_effect=[baseline, first, combined])
        with patch.dict(choose_breaks.__globals__, {"probe": probe}):
            self.assertEqual(choose_breaks("typst", "test.typ", []), ([2], first))
        self.assertEqual([call.args[-1] for call in probe.call_args_list], [[], [2], [2, 6]])

    @unittest.skipUnless(shutil.which("pandoc"), "Pandoc is required to exercise the Lua filter")
    def test_cell_end_anchor_stays_before_explicit_trailing_break(self):
        result = subprocess.run(
            ["pandoc", f"--data-dir={REPO}", "--defaults=seminar", "-M", "seminar-pagination=true"],
            input="| Head | Value |\n|---|---|\n| First<br> | Second |\n",
            capture_output=True, text=True, check=True,
        )
        line = next(line for line in result.stdout.splitlines() if ">]First#box(" in line)
        self.assertIn('kind: "end"', line)
        self.assertTrue(line.endswith("]#linebreak()],"))

    def test_passes_layout_options_to_eval(self):
        self.assertEqual(
            engine["eval_options"](["--input=foo=bar", "--root", "here", "--ignore-system-fonts", "--pdf-standard=a-2b"]),
            ["--input", "foo=bar", "--root", "here", "--ignore-system-fonts"],
        )

    @unittest.skipUnless(
        all(shutil.which(tool) for tool in ("pandoc", "typst", "pdftotext")),
        "Pandoc, Typst and Poppler are required for an end-to-end layout check",
    )
    def test_portrait_lead_ins_keep_headings_and_preserve_the_following_page(self):
        source = """Opening paragraph.

# Table section

## Summary

A short introduction.

```{{=typst}}
#pagebreak()
```

| Category | Description |
|---|---|
| A | B |

{separator}

# Following section

This paragraph should not move.
"""
        with tempfile.TemporaryDirectory() as directory:
            for dedicated in (True, False):
                with self.subTest(dedicated=dedicated):
                    doc = Path(directory) / "portrait.md"
                    pdf = doc.with_suffix(".pdf")
                    separator = "```{=typst}\n#pagebreak()\n```" if dedicated else ""
                    doc.write_text(source.format(separator=separator), encoding="utf-8")
                    result = subprocess.run(
                        ["pandoc", f"--data-dir={REPO}", "--defaults=seminar",
                         "-M", "seminar-pagination=thorough", "--toc", str(doc), "-o", str(pdf)],
                        capture_output=True, text=True, check=True,
                    )
                    pages = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True).split("\f")
                    if dedicated:
                        self.assertIn("moved lead-ins onto 1 table page(s)", result.stderr)
                        self.assertNotIn("Table Section", pages[1])
                        for item in ("Table Section", "Summary", "A short introduction.", "Category"):
                            self.assertIn(item, pages[2])
                        self.assertIn("This paragraph should not move.", pages[3])
                    else:
                        self.assertNotIn("moved lead-ins", result.stderr)
                        self.assertIn("Table Section", pages[1])
                        self.assertIn("This paragraph should not move.", pages[2])
