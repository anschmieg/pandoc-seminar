"""Verify that existing Seminar figure and table references resolve in LaTeX."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"
EXAMPLES = EXPORT.parents[2] / "examples"


def export(source, suffix):
    with tempfile.TemporaryDirectory() as scratch:
        markdown = Path(scratch) / "fixture.md"
        markdown.write_text(source, encoding="utf-8")
        output = markdown.with_suffix(f".{suffix}")
        result = subprocess.run(
            [str(EXPORT), str(markdown), "-o", str(output)],
            cwd=EXAMPLES, capture_output=True, text=True,
        )
        if result.returncode:
            raise AssertionError(result.stderr)
        if suffix == "pdf":
            return subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
        return output.read_text(encoding="utf-8")


class ReferenceTest(unittest.TestCase):
    def test_forward_references_use_native_caption_numbers(self):
        source = """
---
toc: true
---

# Fixture heading for `@result_plot`{=typst}

See `@result_plot`{=typst} and `@observations:final`{=typst}.

![First figure](figure.svg)

![Second figure](figure.svg){#result_plot}

| Category | Value |
|----------|-------|
| One      | 1     |

: First table

| Category | Value |
|----------|-------|
| Two      | 2     |

: Second table {#observations:final}
"""
        text = export(source, "pdf")
        self.assertIn("See Figure 2 and Table 2.", " ".join(text.split()))
        self.assertEqual(text.count("Fixture heading for Figure 2"), 2)
        self.assertNotIn("??", text)

    def test_only_exact_references_to_captioned_figures_and_tables_are_converted(self):
        source = """
Known `@known`{=typst}.

Unresolved `@absent`{=typst}, heading `@other`{=typst},
and compound markup `@known #text("foreign")`{=typst}.

# Another heading {#other}

![Fixture figure](figure.svg){#known}
"""
        tex = export(source, "tex")
        self.assertIn(r"\autoref{known}", tex)
        self.assertEqual(tex.count(r"\autoref{"), 1)
        self.assertNotIn("foreign", tex)


if __name__ == "__main__":
    unittest.main()
