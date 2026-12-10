"""Verify optional breaks in inline calls at matching A4 geometry."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def export(source, suffix, native=False):
    with tempfile.TemporaryDirectory() as scratch:
        markdown = Path(scratch) / "fixture.md"
        markdown.write_text(source, encoding="utf-8")
        output = markdown.with_suffix(f".{suffix}")
        command = [
            "pandoc", "--standalone", "--pdf-engine=tectonic", "-V", "papersize=a4",
            "-V", "geometry:margin=25.4mm", "-V", "fontsize=11pt",
            "-V", "mainfont=LibertinusSerif-Regular.otf",
        ] if native else [str(EXPORT)]
        result = subprocess.run(
            [*command, str(markdown), "-o", str(output)],
            cwd=scratch, capture_output=True, text=True,
        )
        if result.returncode:
            raise AssertionError(result.stderr)
        if suffix == "pdf":
            text = subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
        else:
            text = output.read_text(encoding="utf-8")
        return text, result.stderr


class InlineCodeBreaksTest(unittest.TestCase):
    def test_long_inline_call_wraps_at_argument_boundaries(self):
        arguments = ",".join(f"field_{index:02}='value{index:02}'" for index in range(12))
        code = f"evaluate({arguments})"
        source = f"Example call **`{code}`** stays readable.\n"
        _, native_log = export(source, "pdf", native=True)
        text, log = export(source, "pdf")
        self.assertIn("Overfull", native_log)
        self.assertNotIn("Overfull", log)
        self.assertIn(code, "".join(text.split()))
        self.assertIn("stays readable.", text)

    def test_does_not_change_codes_in_headings_cells_or_links(self):
        source = """
# Heading `head(x)`

In prose use `f(1, 2)` with `short_id` and [`go(x)`](https://example.org).

| Label | Value |
|-------|-------|
| A     | `cell(x)` |
"""
        tex, _ = export(source, "tex")
        self.assertEqual(tex.count(r"\allowbreak{}"), 2)
        for token in ("head(x)", "go(x)", "cell(x)", r"short\_id"):
            self.assertIn(r"\texttt{" + token + "}", tex)


if __name__ == "__main__":
    unittest.main()
