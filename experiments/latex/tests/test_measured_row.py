"""Regression cases for native and split longtable row placement."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def render(folder, count, native=False):
    source = folder / f"case-{count}.html"
    prose = " ".join(
        f"Word{index:03d} The class reviews the steps and writes down what it has learned."
        for index in range(1, count + 1)
    )
    source.write_text(
        "<table><thead><tr><th>Label</th><th>Details</th></tr></thead><tbody>"
        f"<tr><td>Identifier</td><td><p>{prose}</p></td></tr>"
        "<tr><td>Next row</td><td>Ordinary short entry.</td></tr></tbody></table>",
        encoding="utf-8",
    )
    output = folder / f"case-{count}-{'native' if native else 'measured'}.pdf"
    command = [str(EXPORT), "-f", "html", str(source), "-o", str(output)]
    if native:
        # Keep the same table and typography and disable just the split branch.
        header = folder / "native.tex"
        header.write_text(r"\renewcommand{\SeminarMeasureRow}[1]{\SeminarTallRowfalse}", encoding="utf-8")
        command.extend(["--include-in-header", str(header)])
    subprocess.run(command, cwd=folder, check=True, capture_output=True)
    return subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)


class MeasuredRowTest(unittest.TestCase):
    def test_native_row_is_preserved_and_clipping_row_is_split(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            near_limit = render(folder, 52)
            native_near_limit = render(folder, 52, native=True)
            self.assertEqual(near_limit, native_near_limit)
            self.assertEqual(len(re.findall(r"Word\d{3}", near_limit)), 52)

            overflow = render(folder, 65)
            native_overflow = render(folder, 65, native=True)
            self.assertLess(len(re.findall(r"Word\d{3}", native_overflow)), 65)
            self.assertEqual(re.findall(r"Word\d{3}", overflow), [f"Word{i:03d}" for i in range(1, 66)])
            pages = [page for page in overflow.split("\f") if page.strip()]
            self.assertGreater(len(pages), 1)
            self.assertTrue(all("Details" in page for page in pages))


if __name__ == "__main__":
    unittest.main()
