"""Verify that measured width selection rejects overflow and shortens real tables."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def render(folder, source, control=False):
    markdown = folder / "fixture.md"
    markdown.write_text(source, encoding="utf-8")
    output = folder / "fixture.pdf"
    command = [str(EXPORT), str(markdown), "-o", str(output)]
    if control:
        header = folder / "control.tex"
        header.write_text(r"\renewcommand{\SeminarWidthMeasure}[2]{}", encoding="utf-8")
        command.extend(["--include-in-header", str(header)])
    result = subprocess.run(command, cwd=folder, check=True, capture_output=True, text=True)
    text = subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
    return text, result.stderr


class MeasuredWidthTest(unittest.TestCase):
    def test_selects_a_shorter_table_and_retains_all_rows(self):
        prose = "The group reviews the readings and checks the evidence. " * 3
        rows = [f"| Stable entry. | Record {index:02}. {prose.strip()} | Stable entry. |"
                for index in range(1, 13)]
        source = "| Field A | Field B | Field C |\n|---|---|---|\n" + "\n".join(rows) + "\n"
        with tempfile.TemporaryDirectory() as scratch:
            measured, log = render(Path(scratch), source)
            control, _ = render(Path(scratch), source, control=True)
        self.assertEqual(measured.count("\f"), 1)
        self.assertGreater(control.count("\f"), measured.count("\f"))
        for index in range(1, 13):
            self.assertEqual(measured.count(f"Record {index:02}."), 1)
        self.assertNotIn("Overfull", log)

    def test_rejects_a_fixed_width_box_with_an_overflowing_line(self):
        source = r"""
| Label | Value |
|-------|-------|
| A     | 1     |

```{=latex}
\SeminarWidthReset
\newcommand{\widthfixture}[1]{%
  \begin{tabular}{>{\raggedright\arraybackslash\SeminarWidthStartCell}p{#1}<{\SeminarWidthEndCell}}
  \texttt{ZZZZZZZZZZZZZZZZZZZZZZ} \\
  \end{tabular}%
}
\SeminarWidthMeasure{0}{\widthfixture{94pt}}
\SeminarWidthMeasure{1}{\widthfixture{160pt}}
\ifnum\SeminarWidthChoice=1
  Fitting candidate.
\else
  Wrong candidate.
\fi
```
"""
        with tempfile.TemporaryDirectory() as scratch:
            text, log = render(Path(scratch), source)
        self.assertIn("Fitting candidate.", text)
        self.assertNotIn("Overfull", log)


if __name__ == "__main__":
    unittest.main()
