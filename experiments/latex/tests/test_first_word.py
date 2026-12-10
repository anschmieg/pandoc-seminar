"""Regression for a first word wider than its fixed-width table cell."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


class FirstWordTest(unittest.TestCase):
    def test_hyphenates_only_when_needed_to_fit(self):
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            source = folder / "table.md"
            source.write_text(
                "---\nlang: en-US\n---\n\n"
                "| Identification | Explanation |\n"
                "|----------------|-------------|\n"
                "| Internationalization | The explanation is short. |\n",
                encoding="utf-8",
            )
            profile = folder / "widths.json"
            profile.write_text('{"1":{"widths":[8,92]}}\n', encoding="utf-8")
            env = os.environ | {"SEMINAR_LATEX_PROFILE": str(profile)}
            pdf = folder / "table.pdf"
            args = [str(EXPORT), str(source), "-o", str(pdf)]
            native_header = folder / "native.tex"
            native_header.write_text(r"\renewcommand{\SeminarFirstWord}[1]{}", encoding="utf-8")
            native = subprocess.run(
                [*args, "--include-in-header", str(native_header)],
                cwd=folder, env=env, check=True, capture_output=True, text=True,
            )
            self.assertIn("Overfull", native.stderr)
            fitted = subprocess.run(
                args, cwd=folder, env=env, check=True, capture_output=True, text=True,
            )
            self.assertNotIn("Overfull", fitted.stderr)
            text = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
            self.assertIn("The explanation is short.", text)


if __name__ == "__main__":
    unittest.main()
