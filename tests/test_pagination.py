"""Regression cases for deciding whether to keep a proposed page break."""

import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

engine = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "typst"))
Layout = engine["Layout"]
improves = engine["improves"]
choose_breaks = engine["choose_breaks"]


def layout(anchors, pages=8, opening=3):
    return Layout({
        "pages": {"physical": pages, "counter": pages},
        "anchors": [
            {
                "key": {
                    "block": block,
                    "row": row,
                    "kind": kind,
                    "opening": opening if block == 2 and kind == "heading" else 0,
                },
                "position": {"page": page, "x": "72pt", "y": f"{y}pt"},
            }
            for block, row, kind, page, y in anchors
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
    def test_accepts_rejoining_at_table(self):
        self.assertTrue(improves(layout(BASE), layout(IMPROVED), 2, 3))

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
            self.assertEqual(choose_breaks("typst", "test.typ", []), [2])
        self.assertEqual([call.args[-1] for call in probe.call_args_list], [[], [2], [2, 6]])

    def test_passes_layout_options_to_eval(self):
        self.assertEqual(
            engine["eval_options"](["--input=foo=bar", "--root", "here", "--ignore-system-fonts", "--pdf-standard=a-2b"]),
            ["--input", "foo=bar", "--root", "here", "--ignore-system-fonts"],
        )
