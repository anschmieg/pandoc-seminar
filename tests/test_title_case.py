import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    all(shutil.which(tool) for tool in ("pandoc", "typst", "pdftotext")),
    "Pandoc, Typst and Poppler are required to check rendered capitalization",
)
class TitleCaseTests(unittest.TestCase):
    def test_german_titles_capitalize_only_the_first_letter_across_inline_markup(self):
        source = """---
lang: de-DE
title: "**über** den Bau und das Auge"
cover: true
toc: true
---

# „**über** *den* Bau und die NASA“

# 2. *äußere* Form und innere Struktur

# …

# eine weitere Überschrift
"""
        with tempfile.TemporaryDirectory() as directory:
            pdf = Path(directory) / "titles.pdf"
            result = subprocess.run(
                ["pandoc", f"--data-dir={REPO}", "--defaults=seminar", "-o", str(pdf)],
                input=source, capture_output=True, text=True, check=True,
            )
            self.assertNotIn("converge", result.stderr)
            rendered = subprocess.check_output(["pdftotext", "-layout", str(pdf), "-"], text=True)
            self.assertIn("Über den Bau und das Auge", rendered)
            for heading in ("„Über den Bau und die NASA“", "2. Äußere Form und innere Struktur", "Eine weitere Überschrift"):
                self.assertEqual(rendered.count(heading), 2)
