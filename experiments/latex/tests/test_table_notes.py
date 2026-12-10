"""Verify that table styling stays out of footnote bodies."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


class TableNoteTest(unittest.TestCase):
    def test_header_and_body_footnotes_keep_native_typography(self):
        source = """| Group[^head] | Observation |
|---|---|
| A | Sample text (with a qualification).[^body] |

: Notes fixture

[^head]: Header note (with *original emphasis*).

[^body]: Body note (with context).
"""
        with tempfile.TemporaryDirectory() as scratch:
            output = Path(scratch) / "notes.tex"
            subprocess.run(
                [str(EXPORT), "--wrap=none", "-o", str(output)],
                input=source, cwd=scratch, check=True, capture_output=True, text=True,
            )
            tex = output.read_text(encoding="utf-8")
            self.assertRegex(tex, r"\\textbf\{Group\\(?:footnotemark\{\}|pandocfootnotemark\{\d+\})\}")
            note_text = r"\\(?:footnotetext|pandocfootnotetext\{\d+\})"
            for body in (r"{Header note (with \emph{original emphasis}).}", "{Body note (with context).}"):
                self.assertRegex(tex, note_text + re.escape(body))

            if r"\pandocfootnotemark" in tex:
                # Pandoc 3.14 and later give each deferred note its own destination.
                pdf = output.with_suffix(".pdf")
                subprocess.run(
                    [str(EXPORT), "-o", str(pdf)], input=source, cwd=scratch,
                    check=True, capture_output=True, text=True,
                )
                destinations = subprocess.check_output(["pdfinfo", "-dests", str(pdf)], text=True)
                self.assertCountEqual(
                    re.findall(r'"Hfootnote\.\d+"', destinations),
                    ['"Hfootnote.1"', '"Hfootnote.2"'],
                )


if __name__ == "__main__":
    unittest.main()
