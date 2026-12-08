# Academic Pandoc + Typst template

A restrained A4 academic layout inspired by Dream Team v11 and editorial v2. Write in Markdown; Pandoc renders Typst source, and Typst compiles PDF. No fonts are bundled. The font list prefers installed Noto Serif, then Noto Serif CJK SC, Georgia, Liberation Serif and DejaVu Serif. Font availability and versions change pagination; Noto Serif CJK SC is a different family from regular Noto Serif.

Install Pandoc 3 and the Typst CLI. Chezmoi installs the bundle under
`~/.pandoc/templates/academic-pandoc-typst/` and registers a Pandoc defaults file.

```sh
pandoc --defaults=academic-pandoc-typst paper.md -o paper.pdf
```

The defaults load citeproc before the two Lua filters. Put `bibliography` and
`csl` in your Markdown frontmatter or pass `--bibliography` and `--csl` on the
command line. To render the bundled example from its directory:

```sh
pandoc --defaults=academic-pandoc-typst example.md --bibliography=references.bib -o /tmp/academic-example.pdf
```

For the Typst layout alone, use the installed template name or the absolute
path to the entry point:

```sh
pandoc paper.md --pdf-engine=typst --template=academic-pandoc-typst -o paper.pdf
pandoc paper.md --pdf-engine=typst --template="$HOME/.pandoc/templates/academic-pandoc-typst/academic.typst" -o paper.pdf
```

Pandoc appends `.typst` when you give it an extensionless template name. The
installation provides a sibling `academic-pandoc-typst.typst` symlink, so the
absolute path ending in `academic-pandoc-typst` also works if you omit the
trailing slash. For a standalone copy of the bundle, point to `academic.typst`
directly. The template supplies the typography, theme, and cover layout.
Use the defaults for automatic table widths, citation processing, and list
placement. Existing commands can still pass `--include-before-body=style.typ`.

## Tables

For simple tables without Pandoc-specified column widths, the Lua filter estimates proportional widths from body text length and longest words, uses compact numeric columns and repeats table headings. It preserves explicit widths when all are specified; mixed-width tables pass through unchanged, including widths inferred by Pandoc from some Markdown table syntaxes. To control widths use a Markdown table form that specifies them (e.g. Pandoc grid or multiline tables), or remove the filter for that document. Spans, row headers and complex table structures pass through Pandoc unchanged. The estimate is character-based, not a font-metric measurement; long URLs, very wide tables, unusual scripts, alignment and tiny columns require visual review or manual adjustment. Filter-generated cells use left alignment except numeric columns, which are centered. It is adapted from the supplied office-tables.lua, without its subject-specific German heading rules.

Tested with Pandoc 3.9 and Typst CLI 0.15.1. All four shared-cover sample pages, five separate-cover pages, and all three synthetic long-table pages were visually inspected. The layout uses A4 with 25.4 mm on all sides. Body text is 11 pt; fixed text edges of 0.8em and -0.2em plus 0.5em leading yield a nominal 1.5em (16.5 pt) baseline interval for ordinary body lines. In the sample PDF, matching glyphs on two adjacent lines measured 16.5 pt apart. Mixed sizes, equations, inline objects and font fallbacks can increase the interval. Paragraph spacing is 1em; heading block spacing is 1.25em above and 0.55em below. This follows [Typst's leading and text-edge model](https://typst.app/docs/reference/model/par/#parameters-leading), not a claim that `leading: 1.5em` means 1.5 line spacing. Regular Noto Serif was absent on the test host; an installed fallback rendered. The CLI warns about unavailable families. The template derives from Pandoc 3.9's default and may need review after upgrades.

## Optional lists and cross-references

Put either or both Boolean switches in the document's YAML preamble (omitting them leaves both lists out):

```yaml
---
list-of-tables: true
list-of-figures: true
list-placement: back  # back (default) or front
line-spacing: 1.5     # default 1.5; e.g. 1 for single spacing
---
```

Captioned figures and tables receive separate automatic numbers. The sample has a numbered image, table and references. Use unique identifiers and raw Typst inline references as shown below; the raw spans target Typst and are not portable to other output formats:

```markdown
![A figure caption](figure.svg){#fig-demo}

| Criterion | Question |
|:--|:--|
| Scope | What is included? |

: A table caption {#tbl-demo}

See `@fig-demo`{=typst} and `@tbl-demo`{=typst}.
```

Keep the blank lines around the caption; Pandoc's `table_captions` and `implicit_figures` extensions must be enabled (they are on in the normal Markdown reader). Use a caption for each item intended to appear in a list; plain uncaptioned tables/images are not numbered figures. Use unique labels, inspect generated PDF and references, and avoid labels that clash with citations. The lists are generated only when their switch is true; when enabled but no matching captioned items exist, an empty titled list may appear. The example enables the contents, table list and figure list; remove the switches to omit them. The theme colour can be changed as described below. Tested with each switch separately, together and absent using Pandoc 3.9 and Typst CLI 0.15.1.

## Placement and spacing

`line-spacing` is a YAML number between 1 and 3; it specifies the ordinary body baseline interval in em. With 11 pt text, 1 is 11 pt and 1.5 is 16.5 pt. Mixed-size content may increase it. The default is 1.5.

Simple tables size columns to their content rather than to the Markdown pipe separator lengths. Headers are bold and shaded, and inline `<br>` or `<br />` creates a line break inside a cell. Set `table-preserve-input-widths: true` in YAML to honor Pandoc's input column widths instead. Complex tables, and tables with only some input widths when that option is enabled, pass through Pandoc unchanged.

`list-placement: back` is the default and puts enabled lists after the bibliography; use `front` to place them after an enabled table of contents and before the text. If you have an appendix and want back lists before it, place the single bibliography marker `::: {#refs}` / `:::` before an explicit top-level fenced Div `::: {.appendix}` containing the appendix. Run `--citeproc` before `list-placement.lua` as shown above. Back lists with an appendix but without a preceding bibliography marker fail closed. This is a convention choice, not a universal rule: follow your institution's guidance; e.g. [Potsdam](https://www.uni-potsdam.de/fileadmin/projects/germanistik/Informationen/Richtlinien_Hausarbeiten_2023-11.pdf) and [Hamburg](https://www.wiso.uni-hamburg.de/en/fachbereich-sozoek/professuren/busch/02-teaching/02-theses/guideline/style-and-citation-guide-german.html) differ. Review all generated contents and page breaks.

## Theme colour

Set an optional quoted YAML colour in six-digit hexadecimal notation, for example:

```yaml
---
theme-color: "#dce9df"
---
```

Typst defaults to `#f1f0ed` when the field is omitted. The colour is used for simple table header backgrounds and the left bar of block quotations; text stays dark. To protect text contrast, colours with relative luminance below 0.70 are rejected, as are malformed values. This is a contrast guard for dark table text, not a guarantee that a very pale decorative quotation bar will be highly visible or that all print devices reproduce colours identically. Complex tables that pass through the filter may not receive the theme styling.

The sample enables `toc: true` along with both optional lists for comparison. The contents, references and list titles use the same level-1 heading scale; placement remains independently configurable as described above. Pandoc's default citation style without an explicit CSL is Chicago author-date; use an institution-specified CSL when required.

## Typography and contents

Contents, References, List of Tables and List of Figures are major sections at heading level 1, with the same 16 pt bold dark serif typography. Use `# References {.unnumbered}` in your Markdown, followed by the bibliography marker shown in the sample: the `unnumbered` class keeps that heading unnumbered even if section numbering is enabled. The generated contents and list headings are also unnumbered and excluded from self-inclusion in the contents. Other major document headings should likewise use `#`; use `##` for their subsections. Body text remains 11 pt with 1.5em nominal baseline spacing by default; paragraph spacing is 1em, heading block spacing 1.25em above and 0.55em below. Test output used Noto Serif CJK SC fallback because regular Noto Serif was unavailable. Font availability and mixed-size content change pagination and spacing.

## Cover and contents

Both `cover` and `toc` default to false when omitted. Use one YAML field: `cover: false` disables it, `cover: true` creates a separate cover, and `cover: shared` places it with the contents. The old `cover-layout` field is rejected with an error so that legacy documents cannot silently change layout: replace `cover: true` + `cover-layout: shared` with `cover: shared`; replace `cover: true` + `cover-layout: separate` with `cover: true`, and remove `cover-layout`.

```yaml
---
cover: shared  # false, true, or shared
title: "Your title"
author: "Your name"
date: "2026-11-22"
institution: "Your institution"
department: "Your department"
course: "Your course"
supervisor: "Your supervisor"
student-id: "Your student ID"
toc: true
---
```

Only title is required for an enabled cover. Author may be a string or simple list; date, institution, department, course, supervisor and student-id are optional. No personal values are supplied automatically. The separate cover has a page break even with no contents. Shared places the cover with contents when enabled and pushes a short contents toward the bottom of the page, with an additional 5 mm below it when space permits; when contents are off, it precedes the body on the same page if space permits. A long contents flows across additional pages before body text. The template does not automatically repeat title metadata in the body; add a Markdown heading if desired. `toc: true` or Pandoc's `--toc` enables contents; absent both, contents are omitted. Review long covers, tables and page breaks.

## Cover groups and long tables

Institution, department, course and supervisor are left-aligned above the centered title; author, student ID and date form a right-aligned group below it. The illustrative values are fictional. You can omit any optional field. When contents span several pages, they continue normally and the body begins after them; a long cover or a long contents can use all available space and therefore cannot always be bottom-aligned.

Short simple tables (at most four rows and 400 text characters) are kept together; longer captioned tables can break across pages and repeat their header. A separate synthetic `table-stress.md`/`table-stress.pdf` illustrates continuation. Complex tables and unusually tall rows require inspection. PDF accessibility tagging was not independently audited.


## Cover references

The separation of institutional/course information, title and author information follows the general grouping shown in the [University of Hamburg Hausarbeit guide, appendix 1](https://www.ew.uni-hamburg.de/einrichtungen/ew2/sozialpaedagogik/files/arbeitsbereich-skj-leitfaden-zum-schreiben-einer-hausarbeit-stand-2023-05-15.pdf). The [University of Potsdam guidance](https://www.uni-potsdam.de/fileadmin/projects/ls-poltheorie/pdfs/Merkblatt_zum_Verfassen_von_Hausarbeiten.pdf) gives examples of the information requested. Left/right alignment and the shared-page contents layout are this template's design choices, not universal university requirements. Follow the actual assignment's instructions. `example.pdf` illustrates shared cover; `example-separate.pdf` illustrates a separate cover.

Cover layout v12: title first, institution details below on the left, author details on the right toward the bottom. Shared contents follow with a minimum gap; long contents flow to subsequent pages. Inspect unusually long cover fields and contents for pagination.
