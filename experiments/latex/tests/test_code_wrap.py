"""Check that LaTeX displays the end of long plain and highlighted code lines."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


class CodeWrapTest(unittest.TestCase):
    def test_long_lines_remain_visible(self):
        line = "START " + "The group reviews its results and records the next step. " * 4 + "ENDMARK"
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            source = folder / "code.md"
            source.write_text(f"```\n{line}\n```\n\n```python\n# {line}\n```\n")
            output = folder / "code.pdf"
            result = subprocess.run(
                [str(EXPORT), str(source), "-o", str(output)],
                cwd=folder, check=True, capture_output=True, text=True,
            )
            self.assertNotIn("Overfull", result.stderr)
            text = subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
            self.assertEqual(text.count("START"), 2)
            self.assertEqual(text.count("ENDMARK"), 2)


if __name__ == "__main__":
    unittest.main()
