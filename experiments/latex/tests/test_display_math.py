"""Verify that native math fits where escaped math text overflows."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


class DisplayMathTest(unittest.TestCase):
    def test_native_inline_math_fits_a_fixed_width_table_heading(self):
        formula = r"\hat{\beta}_{\mathrm{sample}}^2"
        escaped = formula.translate(str.maketrans({"\\": r"\\", "_": r"\_", "^": r"\^"}))
        headings = {
            "literal": (r"[\\\(" + escaped + r"\\\)]{.math .inline}", True),
            "math": ("[$" + formula + "$]{.math .inline}", False),
        }
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            for name, (heading, overfull) in headings.items():
                with self.subTest(name=name):
                    source = f"| {heading} | Recorded observation |\n|---|---|\n| A | Measurement accepted. |\n"
                    document = json.loads(subprocess.check_output(
                        ["pandoc", "-f", "markdown", "-t", "json"], input=source, text=True,
                    ))
                    for column, width in zip(document["blocks"][0]["c"][2], (0.18, 0.82)):
                        column[1] = {"t": "ColWidth", "c": width}
                    fixture = folder / f"{name}.json"
                    fixture.write_text(json.dumps(document), encoding="utf-8")
                    result = subprocess.run(
                        [str(EXPORT), "-f", "json", str(fixture), "-o", str(fixture.with_suffix(".pdf"))],
                        cwd=folder, check=True, capture_output=True, text=True,
                    )
                    self.assertEqual("Overfull" in result.stderr, overfull)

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
