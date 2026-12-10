"""Verify that Seminar's list settings reach LaTeX's native lists."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"
EXAMPLES = EXPORT.parents[2] / "examples"
BODY = """# Main text

The body starts here [@example2020].

![Fixture image](figure.svg){#fig-fixture}

| Category | Value |
|----------|-------|
| Example  | 1     |

: Fixture table {#tbl-fixture}

# References

::: {#refs}
:::

::: {.appendix}
# Appendix

The appendix starts here.
:::
"""


def export(settings, *options, suffix="pdf", body=BODY):
    with tempfile.TemporaryDirectory() as scratch:
        source = Path(scratch) / "fixture.md"
        source.write_text(f"---\ntoc: true\n{settings}---\n\n{body}", encoding="utf-8")
        output = source.with_suffix(f".{suffix}")
        result = subprocess.run(
            [str(EXPORT), str(source), "--bibliography=references.bib", *options, "-o", str(output)],
            cwd=EXAMPLES, capture_output=True, text=True,
        )
        if result.returncode:
            raise AssertionError(result.stderr)
        if suffix == "tex":
            return output.read_text(encoding="utf-8")
        return subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)


class ListPlacementTest(unittest.TestCase):
    def test_back_lists_contain_numbered_entries_between_references_and_appendix(self):
        text = export("list-of-tables: true\nlist-of-figures: true\n")
        self.assertIn("A Fictional Study of Evidence", text)
        tables = text.index("List of Tables")
        figures = text.index("List of Figures")
        self.assertLess(text.index("A Fictional Study of Evidence"), tables)
        self.assertLess(tables, figures)
        self.assertLess(figures, text.index("The appendix starts here."))
        self.assertRegex(text[tables:figures], r"1\s+Fixture table\s+(?:\.\s+)+\d+")
        self.assertRegex(text[figures:], r"1\s+Fixture image\s+(?:\.\s+)+\d+")

    def test_front_list_follows_the_contents_and_honors_each_switch(self):
        text = export(
            "list-of-figures: true\nlist-of-tables: false\nlist-placement: front\n",
        )
        self.assertLess(text.index("Contents"), text.index("List of Figures"))
        self.assertLess(text.index("List of Figures"), text.index("The body starts here"))
        self.assertNotIn("List of Tables", text)

    def test_queued_figures_finish_before_the_back_list_and_appendix(self):
        figures = "\n\n".join(
            f"![Result caption {number}](figure.svg){{#fig-{number} height=90mm}}"
            for number in range(1, 5)
        )
        body = f"""# Results

The final result is in `@fig-4`{{=typst}}.

{figures}

The results section ends here.

::: {{#refs}}
:::

::: {{.appendix}}
# Appendix

The appendix starts here.
:::
"""
        text = export("list-of-figures: true\n", body=body)
        list_offset = text.index("List of Figures")
        self.assertIn("The final result is in Figure 4.", " ".join(text.split()))
        self.assertLess(list_offset, text.index("The appendix starts here."))
        for number in range(1, 5):
            caption_offset = text.index(f"Figure {number}: Result caption {number}")
            self.assertLess(caption_offset, list_offset)
            page = text.count("\f", 0, caption_offset) + 1
            self.assertRegex(
                text[list_offset:], rf"{number}\s+Result caption {number}\s+(?:\.\s+)+{page}\b",
            )

    def test_native_list_option_does_not_duplicate_a_seminar_list(self):
        tex = export("list-of-tables: true\n", "-V", "lot", suffix="tex")
        self.assertEqual(tex.count(r"\listoftables"), 1)


if __name__ == "__main__":
    unittest.main()
