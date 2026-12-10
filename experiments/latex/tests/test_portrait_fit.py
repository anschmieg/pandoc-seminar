"""Verify portrait-fit decisions and the surrounding landscape boundaries."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"
FIGURE_ASSET = EXPORT.parents[2] / "examples" / "figure.svg"


def export(source_text, override=None):
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        source = folder / "fixture.md"
        source.write_text(source_text, encoding="utf-8")
        output = folder / "fixture.pdf"
        command = [str(EXPORT), str(source), "-o", str(output)]
        if override is not None:
            header = folder / "orientation.tex"
            header.write_text(override, encoding="utf-8")
            command.extend(["--include-in-header", str(header)])
        result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        info = subprocess.check_output(["pdfinfo", "-f", "1", "-l", "4", str(output)], text=True)
        landscape = [int(angle) == 90 for angle in re.findall(r"^Page\s+\d+ rot:\s+(\d+)", info, re.M)]
        text = subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
        return landscape, text, result.stderr


def identifier_fixture(length):
    identifier = "Z" * length
    detail = "Compare the readings and review the evidence before writing the synthesis."
    row = f"| `{identifier}` | Read and record. | Review available data. | {detail} {detail} |\n"
    return (
        "# Synthetic measurements\n\n"
        "The following table summarizes the review.\n\n"
        "| Identifier | Observation | Method | Interpretation |\n"
        "|------------|-------------|--------|----------------|\n" + row * 3
    )


class PortraitFitTest(unittest.TestCase):
    def test_captioned_table_and_lead_in_use_space_that_already_fits(self):
        source = r"""---
toc: true
numbersections: true
list-of-tables: true
---

See \autoref{tbl-compact} and the heading on page \pageref{table-scope}.

Opening text.

```{=latex}
\vspace*{.68\textheight}
```

# Table scope {#table-scope}

The table reports the observations.

| Group | Observation |
|---|---|
| Record01 | Measurement accepted. |

: Compact caption {#tbl-compact}

Closing text.
"""
        landscape, text, log = export(source)
        first_page = text.split("\f", 1)[0]
        self.assertFalse(landscape[0])
        self.assertRegex(first_page, r"(?m)^\s*1\s+Table scope\s*$")
        self.assertIn("The table reports the observations.", first_page)
        self.assertIn("Table 1: Compact caption", first_page)
        self.assertIn("Record01", first_page)
        self.assertIn("See Table 1 and the heading on page 1.", " ".join(first_page.split()))
        self.assertRegex(text, r"1\s+Compact caption\s+(?:\.\s+)+1\b")
        self.assertNotIn("Overfull", log)

    def test_short_captioned_table_stays_whole_near_a_page_boundary(self):
        rows = "".join(f"| Record{index} | Measurement accepted. |\n" for index in range(1, 7))
        source = (
            "---\nlist-of-tables: true\n---\n\n"
            "See \\autoref{tbl-compact}.\n\nOpening text.\n\n"
            "```{=latex}\n\\vspace*{.81\\textheight}\n```\n\n"
            "| Group | Observation |\n|---|---|\n" + rows
            + "\n: Compact caption {#tbl-compact}\n\nClosing text.\n"
        )
        _, native, _ = export(source, r"\renewcommand{\SeminarReserveCaptionedTable}[1]{}")
        self.assertEqual(sum("Record" in page for page in native.split("\f")), 2)

        landscape, text, log = export(source)
        self.assertEqual(landscape, [False, False])
        table_pages = [page for page in text.split("\f") if "Record" in page]
        self.assertEqual(len(table_pages), 1)
        self.assertTrue(all(f"Record{index}" in table_pages[0] for index in range(1, 7)))
        self.assertIn("Table 1: Compact caption", table_pages[0])
        self.assertIn("See Table 1.", text)
        self.assertRegex(text, r"1\s+Compact caption\s+(?:\.\s+)+2\b")
        self.assertNotIn("Overfull", log)

    def test_table_that_fits_a_blank_portrait_page_keeps_rows_together(self):
        detail = "Compare the readings and review the evidence before writing the synthesis."
        rows = "".join(
            f"| Record{index} | Read and record. | Review available data. | {detail} {detail} |\n"
            for index in range(5)
        )
        source = (
            "Preface marker.\n\n"
            "```{=latex}\n\\vspace*{.37\\textheight}\n```\n\n"
            "# Table heading\n\nLead-in marker.\n\n"
            "| Identifier | Observation | Method | Interpretation |\n"
            "|---|---|---|---|\n" + rows + "\nFollowing prose marker.\n"
        )
        _, text, log = export(source)
        table_pages = [page for page in text.split("\f") if "Record0" in page]
        self.assertEqual(len(table_pages), 1)
        self.assertIn("Lead-in marker.", table_pages[0])
        self.assertTrue(all(f"Record{index}" in table_pages[0] for index in range(5)))
        self.assertNotIn("Overfull", log)

    def test_clean_portrait_table_and_lead_in_stay_on_one_page(self):
        source = identifier_fixture(16)
        landscape, text, log = export(source)
        control, _, _ = export(source, r"\renewcommand{\SeminarTryPortrait}[1]{\SeminarPortraitfalse}")
        self.assertEqual(control, [True])
        self.assertEqual(landscape, [False])
        self.assertNotIn("Overfull", log)
        self.assertEqual(text.count("Z" * 16), 3)
        self.assertLess(text.index("table summarizes the review"), text.index("Identifier"))

    def test_portrait_overflow_preserves_landscape(self):
        source = identifier_fixture(22)
        landscape, text, log = export(source)
        forced, _, forced_log = export(
            source, r"\renewcommand{\SeminarTryPortrait}[1]{\SeminarPortraittrue\SeminarPortraitSpace=0pt}",
        )
        self.assertEqual(forced, [False])
        self.assertIn("Overfull", forced_log)
        self.assertEqual(landscape, [True])
        self.assertNotIn("Overfull", log)
        self.assertEqual(text.count("Z" * 22), 3)

    def test_landscape_table_keeps_adjacent_figures_and_their_references(self):
        figures = "\n\n".join(
            f"![Prior illustration {number}](<{FIGURE_ASSET}>){{#fig-{number} height=90mm}}"
            for number in range(1, 5)
        )
        table = identifier_fixture(22) + "\n: Measurement table {#tbl-measurements}\n"
        source = f"""---
list-of-figures: true
---

# Portrait illustrations

{figures}

{table}
# Following illustrations

References resolve to `@fig-4`{{=typst}}, `@tbl-measurements`{{=typst}}, and `@fig-next`{{=typst}}.

![Following illustration](<{FIGURE_ASSET}>){{#fig-next height=90mm}}
"""
        landscape, text, log = export(source)
        pages = text.removesuffix("\f").split("\f")
        self.assertEqual(len(pages), len(landscape))
        markers = (
            ("Figure 4: Prior illustration 4", False),
            ("Table 1: Measurement table", True),
            ("Figure 5: Following illustration", False),
        )
        entries = text.split("List of Figures", 1)[1]
        ordered_pages = []
        for marker, is_landscape in markers:
            page_number = next(index for index, page in enumerate(pages) if marker in page)
            self.assertEqual(landscape[page_number], is_landscape, marker)
            ordered_pages.append(page_number)
            if not is_landscape:
                caption = re.escape(marker.split(": ", 1)[1])
                self.assertRegex(entries, rf"{caption}\s+(?:\.\s+)+{page_number + 1}\b")
        self.assertLess(ordered_pages[0], ordered_pages[1])
        self.assertLess(ordered_pages[1], ordered_pages[2])
        self.assertIn("Synthetic measurements", pages[ordered_pages[1]])
        self.assertIn("Following illustrations", pages[ordered_pages[2]])
        self.assertIn("References resolve to Figure 4, Table 1, and Figure 5.", " ".join(text.split()))
        self.assertNotIn("Overfull", log)


if __name__ == "__main__":
    unittest.main()
