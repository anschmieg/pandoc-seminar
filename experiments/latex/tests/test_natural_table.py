"""Regression cases for measured natural-width tables at both nesting levels."""

import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def render(folder, wide, native=False, in_section=True, links=False):
    first = "Average observed change in the comparison group" if wide else "Change"
    second = "Average relative change in the treatment group" if wide else "Relative"
    group = "<https://ex.org/a>" if links else "A"
    value = "[0.13](https://ex.org/data)" if links else "0.13"
    table_source = (
        f"| Group | Count | {first} | Score | {second} |\n"
        "|:--|--:|--:|--:|--:|\n"
        f"| {group} | 42 | 0.12 | 4 | {value} |\n\n"
        ": Fixture caption\n\n"
    )
    if in_section:
        table_source = f"::: {{.section}}\n\n{table_source}:::\n"
    source = "See Table \\ref{tab:fixture}.\n\n" + table_source
    document = json.loads(subprocess.check_output(
        ["pandoc", "-f", "markdown", "-t", "json"], input=source, text=True,
    ))
    blocks = document["blocks"]
    if in_section:
        blocks = next(block["c"][1] for block in blocks if block["t"] == "Div")
    table = next(block for block in blocks if block["t"] == "Table")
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
        for in_section in (True, False):
            with self.subTest(in_section=in_section), tempfile.TemporaryDirectory() as scratch:
                folder = Path(scratch)
                fitted, _ = render(folder, wide=False, in_section=in_section)
                native, _ = render(folder, wide=False, native=True, in_section=in_section)
                self.assertEqual(fitted, native)

    def test_overflow_fallback_preserves_caption_and_reference(self):
        for in_section in (True, False):
            with self.subTest(in_section=in_section), tempfile.TemporaryDirectory() as scratch:
                folder = Path(scratch)
                _, native_log = render(folder, wide=True, native=True, in_section=in_section)
                self.assertIn("Overfull", native_log)
                wrapped, log = render(folder, wide=True, in_section=in_section)
                self.assertNotIn("Overfull", log)
                self.assertEqual(wrapped.count("Fixture caption"), 1)
                self.assertRegex(wrapped, re.compile(r"See Table\s+1\."))
                self.assertIn("0.13", wrapped)

    def test_links_survive_measurement_without_duplicate_annotations(self):
        for wide in (False, True):
            with self.subTest(wide=wide), tempfile.TemporaryDirectory() as scratch:
                folder = Path(scratch)
                text, log = render(folder, wide=wide, in_section=False, links=True)
                self.assertNotIn("Overfull", log)
                self.assertIn("0.13", text)
                urls = subprocess.check_output(
                    ["pdfinfo", "-url", str(folder / "fixture.pdf")], text=True,
                )
                self.assertCountEqual(
                    re.findall(r"https://\S+", urls),
                    ["https://ex.org/a", "https://ex.org/data"],
                )
                if not wide:
                    native, _ = render(folder, wide=False, native=True, in_section=False, links=True)
                    self.assertEqual(text, native)


if __name__ == "__main__":
    unittest.main()
