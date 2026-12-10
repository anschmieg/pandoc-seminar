"""Verify cover ordering with Pandoc's native frontmatter and includes."""

import subprocess
import tempfile
import unittest
from pathlib import Path


EXPORT = Path(__file__).resolve().parents[1] / "export"


def export(cover, metadata="", includes=(), *, pdf=False):
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        source = folder / "document.md"
        source.write_text(
            f"---\ntitle: Fixture cover title\ncover: {cover}\n{metadata}---\n\n"
            "# Opening section\n\nFixture body starts here.\n",
            encoding="utf-8",
        )
        output = source.with_suffix(".pdf" if pdf else ".tex")
        command = [str(EXPORT), str(source), "--toc", "-o", str(output)]
        for index, content in enumerate(includes):
            include = folder / f"include-{index}.tex"
            include.write_text(content, encoding="utf-8")
            command.extend(["--include-before-body", str(include)])
        result = subprocess.run(command, cwd=folder, capture_output=True, text=True)
        if result.returncode:
            raise AssertionError(result.stderr)
        if pdf:
            return subprocess.check_output(["pdftotext", "-layout", str(output), "-"], text=True)
        return output.read_text(encoding="utf-8").split(r"\begin{document}", 1)[1]


class CoverOrderTest(unittest.TestCase):
    def test_shared_cover_precedes_yaml_include_and_contents(self):
        body = export("shared", 'include-before: "Metadata include marker."\n')
        include = body.index("Metadata include marker.")
        self.assertLess(body.index("Fixture cover title"), include)
        self.assertLess(include, body.index(r"\tableofcontents"))
        self.assertLess(body.index(r"\tableofcontents"), body.index("Fixture body starts here."))
        self.assertEqual(body.count("Fixture cover title"), 1)

    def test_dedicated_cover_precedes_cli_includes_and_contents(self):
        text = export("true", includes=("First CLI include.", "Second CLI include."), pdf=True)
        cover, body = text.split("\f")[:2]
        self.assertIn("Fixture cover title", cover)
        self.assertNotIn("Contents", cover)
        self.assertLess(body.index("First CLI include."), body.index("Second CLI include."))
        self.assertLess(body.index("Second CLI include."), body.index("Contents"))
        self.assertLess(body.index("Contents"), body.index("Fixture body starts here."))

    def test_disabled_cover_uses_native_title(self):
        body = export("false")
        self.assertLess(body.index(r"\maketitle"), body.index(r"\tableofcontents"))
        self.assertNotIn(r"\begin{titlepage}", body)


if __name__ == "__main__":
    unittest.main()
