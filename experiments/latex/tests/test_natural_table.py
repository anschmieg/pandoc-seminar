"""Regression cases for measured natural-width tables inside sections."""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def render(folder, wide, native=False):
    first = "Average observed change in the comparison group" if wide else "Change"
    second = "Average relative change in the treatment group" if wide else "Relative"
    source = (
        "See Table \\ref{tab:fixture}.\n\n"
        "::: {.section}\n\n"
        f"| Group | Count | {first} | Score | {second} |\n"
        "|:--|--:|--:|--:|--:|\n"
        "| A | 42 | 0.12 | 4 | 0.13 |\n\n"
        ": Fixture caption\n\n"
        ":::\n"
    )
    document = json.loads(subprocess.check_output(
        ["pandoc", "-f", "markdown", "-t", "json"], input=source, text=True,
    ))
    section = next(block for block in document["blocks"] if block["t"] == "Div")
    table = next(block for block in section["c"][1] if block["t"] == "Table")
    table["c"][0][0] = "tab:fixture"
    for column in table["c"][2]:
        column[1] = {"t": "ColWidthDefault"}
    fixture = folder / "fixture.json"
    fixture.write_text(json.dumps(document), encoding="utf-8")
    pdf = folder / "fixture.pdf"
    command = [str(EXPORT), "-f", "json", str(fixture), "-o", str(pdf)]
    if native:
        header = folder / "native.tex"
        header.write_text(
            r"\renewcommand{\SeminarMeasureNaturalWidth}[1]{\SeminarWideTablefalse}",
            encoding="utf-8",
        )
        command.extend(["--include-in-header", str(header)])
    result = subprocess.run(command, cwd=folder, check=True, capture_output=True, text=True)
    text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
    return text, result.stderr


class NaturalTableTest(unittest.TestCase):
    def test_fitting_table_uses_the_native_layout(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            fitted, _ = render(folder, wide=False)
            native, _ = render(folder, wide=False, native=True)
            self.assertEqual(fitted, native)

    def test_overflow_fallback_preserves_caption_and_reference(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            _, native_log = render(folder, wide=True, native=True)
            self.assertIn("Overfull", native_log)
            wrapped, log = render(folder, wide=True)
            self.assertNotIn("Overfull", log)
            self.assertEqual(wrapped.count("Fixture caption"), 1)
            self.assertRegex(wrapped, re.compile(r"See Table\s+1\."))
            self.assertIn("0.13", wrapped)


if __name__ == "__main__":
    unittest.main()
