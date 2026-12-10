"""Verify that table styling stays out of footnote bodies."""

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
        self.assertIn(r"\textbf{Group\footnotemark{}}", tex)
        self.assertIn(r"\footnotetext{Header note (with \emph{original emphasis}).}", tex)
        self.assertIn(r"\footnotetext{Body note (with context).}", tex)


if __name__ == "__main__":
    unittest.main()
