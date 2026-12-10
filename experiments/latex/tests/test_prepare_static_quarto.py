"""Exercise source preparation independently of the exporter and Quarto."""

import runpy
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "prepare-static-quarto.py"
prepare = runpy.run_path(str(SCRIPT))["prepare"]


class PrepareStaticQuartoTest(unittest.TestCase):
    def test_only_the_language_attribute_changes(self):
        source = b"```{r}\r\n#| echo: false\r\nplot(data)\r\n```\r\n\r\n~~~{mermaid}\nA --> B\n~~~\n"
        expected = source.replace(b"{r}", b"{.r}").replace(b"{mermaid}", b"{.mermaid}")
        self.assertEqual(prepare(source), expected)
        self.assertEqual(prepare(expected), expected)

    def test_preserves_other_fences_and_unclosed_input(self):
        source = (
            b"---\nnotes: |\n  ```{r}\n  unchanged\n  ```\n---\n\n"
            b"````text\n\n```{r}\nexample of a fence\n```\n\n````\n\n"
            b"```{r, echo=FALSE}\nunchanged\n```\n\n"
            b"```{r}\nunclosed"
        )
        self.assertEqual(prepare(source), source)


if __name__ == "__main__":
    unittest.main()
