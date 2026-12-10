"""Verify that the portrait-fit probe can distinguish cell overflow from fit."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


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


if __name__ == "__main__":
    unittest.main()
