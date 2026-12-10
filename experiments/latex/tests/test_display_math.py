"""Verify that native display math fits where escaped math text overflows."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


class DisplayMathTest(unittest.TestCase):
    def test_native_math_and_escaped_text_remain_distinct(self):
        formula = (
            r"\frac{1+\sum_{j=1}^{4}\gamma_j^2}{1+\sum_{j=1}^{4}\delta_j^2}"
            r"+\frac{1+\sum_{k=1}^{4}\eta_k^2}{1+\sum_{k=1}^{4}\theta_k^2}"
        )
        escaped = formula.translate(str.maketrans({"\\": r"\\", "_": r"\_", "^": r"\^"}))
        variants = {
            "literal": (r"[\\\[" + escaped + r"\\\]]{.math .display}", True),
            "math": ("[$$" + formula + "$$]{.math .display}", False),
        }
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            for name, (source, overfull) in variants.items():
                with self.subTest(name=name):
                    markdown = folder / f"{name}.md"
                    markdown.write_text(source + "\n", encoding="utf-8")
                    output = markdown.with_suffix(".pdf")
                    result = subprocess.run(
                        [str(EXPORT), str(markdown), "-o", str(output)],
                        cwd=folder, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual("Overfull" in result.stderr, overfull)


if __name__ == "__main__":
    unittest.main()
