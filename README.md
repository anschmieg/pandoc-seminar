# Academic Pandoc + Typst

Install Pandoc 3 and the Typst CLI, then unzip this folder. Open a terminal
in the extracted `academic-pandoc-typst` folder and run:

```sh
cd templates/academic-pandoc-typst
pandoc --defaults=../../defaults/academic-pandoc-typst.yaml example.md --bibliography=references.bib -o example.pdf
```

For your own document, run Pandoc from the folder containing your Markdown.
Pass the path to the extracted defaults file:

```sh
pandoc --defaults="/path/to/academic-pandoc-typst/defaults/academic-pandoc-typst.yaml" paper.md -o paper.pdf
```

Replace `/path/to` with the actual location. Add `--bibliography=references.bib`
if your document uses citations and you have a bibliography file by that name.
The template uses installed fonts. See the [template guide](templates/academic-pandoc-typst/README.md)
for cover settings, theme colours, lists, and tables.

## Updating a Git checkout

If you installed by cloning this repository, update it from its root:

```sh
git pull --ff-only
```

Keep your papers and their bibliography files outside the checkout so updates
can apply cleanly. The same defaults path works after each update.
