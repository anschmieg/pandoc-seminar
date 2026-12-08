# Seminar

Seminar is a Pandoc template for academic papers. It uses Typst to produce
A4 PDFs from Markdown, with optional covers, contents, and lists of figures
and tables.

Install Pandoc 3 and the Typst CLI. From the repository root, render the example:

```sh
cd examples
pandoc --data-dir=.. --defaults=seminar example.md --bibliography=references.bib -o example.pdf
```

From your own document directory, point Pandoc at the checkout:

```sh
pandoc --data-dir="/path/to/pandoc-seminar" --defaults=seminar paper.md -o paper.pdf
```

You can also pass the defaults file by its full path:

```sh
pandoc --defaults="/path/to/pandoc-seminar/defaults/seminar.yaml" paper.md -o paper.pdf
```

If `--defaults=seminar` reports `seminar: withBinaryFile: does not exist`,
Pandoc could not find the named defaults file. Cloning the repository does
not register it with Pandoc. Use either command above. If you installed
Seminar through chezmoi, check the `User data directory` line in
`pandoc --version`; you can point `--data-dir` to `$HOME/.pandoc` explicitly
when Pandoc uses a different directory.

The defaults load citeproc and the Lua filters for table widths and list
placement. A plain Markdown file is enough. If you have citation data, use inline
`references`, declare a bibliography in YAML, or pass
`--bibliography=references.bib`. If a local bibliography or CSL file is missing,
Seminar warns and continues. Unresolved citations appear with a question mark.

Seminar defaults to Libertinus Serif and New Computer Modern, both included
with the Typst CLI. Set `mainfont` in YAML to prefer another installed font.

To use the layout on its own:

```sh
pandoc --data-dir="/path/to/pandoc-seminar" --pdf-engine=typst --template=seminar paper.md -o paper.pdf
```

See the [template guide](docs/template-guide.md) for frontmatter options.
Keep your own documents outside the checkout. To update a clone, run
`git pull --ff-only` from its root.
