"""Verify that the portrait-fit probe can distinguish cell overflow from fit."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def export(identifier_length, override=None):
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        identifier = "Z" * identifier_length
        detail = "Compare the readings and review the evidence before writing the synthesis."
        row = f"| `{identifier}` | Read and record. | Review available data. | {detail} {detail} |\n"
        source = folder / "fixture.md"
        source.write_text(
            "# Synthetic measurements\n\n"
            "The following table summarizes the review.\n\n"
            "| Identifier | Observation | Method | Interpretation |\n"
            "|------------|-------------|--------|----------------|\n" + row * 3,
            encoding="utf-8",
        )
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


class PortraitFitTest(unittest.TestCase):
    def test_clean_portrait_table_and_lead_in_stay_on_one_page(self):
        landscape, text, log = export(16)
        control, _, _ = export(16, r"\renewcommand{\SeminarTryPortrait}[1]{\SeminarPortraitfalse}")
        self.assertEqual(control, [True])
        self.assertEqual(landscape, [False])
        self.assertNotIn("Overfull", log)
        self.assertEqual(text.count("Z" * 16), 3)
        self.assertLess(text.index("table summarizes the review"), text.index("Identifier"))

    def test_portrait_overflow_preserves_landscape(self):
        landscape, text, log = export(22)
        forced, _, forced_log = export(
            22, r"\renewcommand{\SeminarTryPortrait}[1]{\SeminarPortraittrue\SeminarPortraitSpace=0pt}",
        )
        self.assertEqual(forced, [False])
        self.assertIn("Overfull", forced_log)
        self.assertEqual(landscape, [True])
        self.assertNotIn("Overfull", log)
        self.assertEqual(text.count("Z" * 22), 3)


if __name__ == "__main__":
    unittest.main()
