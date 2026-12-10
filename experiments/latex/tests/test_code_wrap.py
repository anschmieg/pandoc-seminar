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
            source.write_text(
                f"```\n{line}\n```\n\n```python\n# {line}\n```\n\n"
                "1. First item marker.\n\n"
                f"    ```\n    {line}\n    ```\n\n"
                "    Continuation marker.\n\n"
                "2. Second item marker.\n",
                encoding="utf-8",
            )
            output = folder / "code.pdf"
            result = subprocess.run(
                [str(EXPORT), str(source), "-o", str(output)],
                cwd=folder, check=True, capture_output=True, text=True,
            )
            self.assertNotIn("Overfull", result.stderr)
            text = subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
            self.assertEqual(text.count("START"), 3)
            self.assertEqual(text.count("ENDMARK"), 3)
            self.assertRegex(text, r"1\.\s+First item marker\.")
            self.assertRegex(text, r"2\.\s+Second item marker\.")
            self.assertLess(text.index("First item marker."), text.rindex("START"))
            self.assertLess(text.rindex("ENDMARK"), text.index("Continuation marker."))
            self.assertLess(text.index("Continuation marker."), text.index("Second item marker."))


if __name__ == "__main__":
    unittest.main()
