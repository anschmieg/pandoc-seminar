# Seminar

Seminar is a Pandoc template for academic papers. It uses Typst to produce
A4 PDFs from Markdown, with optional covers, contents, and lists of figures
and tables.

Install Pandoc 3, Python 3, and Typst 0.15 or newer. From the repository root,
render the example:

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

### Install the short commands on macOS or Linux

Run `pandoc --version` and check its `User data directory`. The commands below
use the usual macOS and Linux path. Set `data` to the reported directory if it
differs, or set `repo` to your existing checkout if it lives elsewhere.

```sh
data="${XDG_DATA_HOME:-$HOME/.local/share}/pandoc"
repo="$data/templates/pandoc-seminar"
mkdir -p "$data/defaults" "$data/templates"
if [ ! -e "$repo" ]; then
  git clone https://github.com/anschmieg/pandoc-seminar.git "$repo"
fi
ln -s "$repo/defaults/seminar.yaml" "$data/defaults/seminar.yaml"
ln -s "$repo/templates/seminar.typst" "$data/templates/seminar.typst"
```

Now `pandoc --defaults=seminar paper.md -o paper.pdf` works from your document
directory. If Pandoc reports `seminar: withBinaryFile: does not exist`, check
that the defaults symlink is in the active data directory and points to the
checkout. You can also use either explicit-path command above.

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

Keep your own documents outside the checkout. To update a clone, run
`git pull --ff-only` from its root.

## Pagination

`pandoc --defaults=seminar` automatically tries to keep split content together,
with its heading when one immediately precedes it. The default can test up
to three table lead-ins in one layout, prioritizing moves that could free
a whole page. In the same trial it can also try moving a short opening
fragment of a split table onto the continuation page. If the combined
change fails validation, it can retry a smaller change within the same
time budget. If no trial passes, it keeps the original export. Set
`seminar-pagination: false` to skip the pass or
`seminar-pagination: thorough` to try more candidates.

Seminar considers measurable top-level blocks that span two adjacent pages, including
paragraphs, tables, lists, quotations, line blocks, and code. Headings at any
level can move with the block that opens their section. Arbitrary raw Typst
markup is left to Typst's normal page flow.

Seminar keeps a move only when the block fits together on its continuation
page, no other tracked block or text unit gains a page, and the total page
count stays the same or decreases. The downstream anchors must agree from a
point within two pages of the original split's continuation. At least two
distinct units must confirm the match inside that window. Cells in the same
row and copies of a repeated header count as one unit. Anchor positions are
compared within 0.1 pt. This checks where the layout resumes without comparing
every line or graphic.

When a table starts on a new page, the pass also tries moving its immediately
preceding headings and short introductory text onto that page. It tries the
longest eligible lead-in first, up to five blocks with 600 characters of prose.
The table must occupy the same number of pages, and every tracked position
outside the move must match. If moving the lead-in eliminates the preceding
page, the table and subsequent content can shift one page earlier while
keeping the same on-page positions after the table. This applies to automatic
landscape pages and portrait tables that start on a new page.

Thorough mode considers up to 12 alternative breaks and up to 12 lead-in moves,
checking each against the layout with any earlier accepted changes. Both modes
reuse table widths and orientations measured in the original layout.

## Cover and contents

Both `cover` and `toc` default to false when omitted. Use one YAML field: `cover: false` disables it, `cover: true` creates a separate cover, and `cover: shared` places it with the contents. The old `cover-layout` field is rejected with an error so that legacy documents cannot silently change layout: replace `cover: true` + `cover-layout: shared` with `cover: shared`; replace `cover: true` + `cover-layout: separate` with `cover: true`, and remove `cover-layout`.

```yaml
---
cover: shared  # false, true, or shared
title: "Your title"
author: "Your name"
institution: "Your institution"
toc: true
---
```

Only title is required for an enabled cover. Author may be a string or simple list; date, institution, department, course, supervisor and student-id are optional. No personal values are supplied automatically. The separate cover has a page break even with no contents. Shared places the cover with contents when enabled and pushes a short contents toward the bottom of the page, with an additional 5 mm below it when space permits; when contents are off, it precedes the body on the same page if space permits. A long contents flows across additional pages before body text. The template does not automatically repeat title metadata in the body; add a Markdown heading if desired. `toc: true` or Pandoc's `--toc` enables contents; absent both, contents are omitted. Review long covers, tables and page breaks.

### Author and institution

`author` and `institution` each accept a single line, a YAML list such as
`author: [Alex Example, Sam Example]`, or a literal block:

```yaml
author: |
  Alex Example
  Sam Example

  Student ID: 12345
  22 November 2026
institution: |
  Dr Morgan Example
  Example University

  Methods Seminar
```

With the Seminar defaults, lines stay separate and blank lines create
paragraph breaks. Use `institution` for the left-hand group, including any
supervisor, department, or course details. Use `author` for the right-hand
group, including any address, student ID, or date. Existing
`department`, `course`, `supervisor`, `student-id`, and `date` fields
still work.

## Custom cover content

With `--defaults=seminar`, put a single top-level fenced Div after the YAML
frontmatter. Use either `cover: true` or `cover: shared` and write the Div
contents as ordinary Markdown.

```markdown
---
title: "Teaching the sense of sight"
cover: shared
toc: true
---

::: cover-content
**Observation focus**

Describe and compare visual impressions.

- Work with a partner.
- Record one observation.
:::

# Lesson plan

The first section of the document starts here.
```

You can also use the YAML literal block below. Indent its contents under
`cover-content: |`. This form also works when using `--template=seminar` alone.
Use one form per document.

```yaml
---
title: "Teaching the sense of sight"
cover: shared
toc: true
cover-content: |
  **Observation focus**

  Describe and compare visual impressions.

  - Work with a partner.
  - Record one observation.
---
```

Custom content sits near the bottom of a separate cover when it fits. On a
shared cover with a table of contents, both sit together near the bottom.
Long content can flow across pages, and cover headings stay out of the table
of contents. On a shared cover with the contents switched off, the custom
content follows the cover details so the body can start on the same page.
When the cover is disabled, the fenced Div stays in the body and the YAML
field is ignored.

## Cover groups and long tables

Institution, department, course and supervisor are left-aligned above the centered title; author, student ID and date form a right-aligned group below it. The illustrative values are fictional. You can omit any optional field. When contents span several pages, they continue normally and the body begins after them; a long cover or a long contents can use all available space and therefore cannot always be bottom-aligned.

Short simple tables (at most four rows and 400 text characters) are kept together; longer captioned tables can break across pages and repeat their header. Complex tables and unusually tall rows require inspection. PDF accessibility tagging was not independently audited.


## Cover references

The separation of institutional/course information, title and author information follows the general grouping shown in the [University of Hamburg Hausarbeit guide, appendix 1](https://www.ew.uni-hamburg.de/einrichtungen/ew2/sozialpaedagogik/files/arbeitsbereich-skj-leitfaden-zum-schreiben-einer-hausarbeit-stand-2023-05-15.pdf). The [University of Potsdam guidance](https://www.uni-potsdam.de/fileadmin/projects/ls-poltheorie/pdfs/Merkblatt_zum_Verfassen_von_Hausarbeiten.pdf) gives examples of the information requested. Left/right alignment and the shared-page contents layout are this template's design choices, not universal university requirements. Follow the actual assignment's instructions.

Cover layout: title first, institution details below on the left, author details on the right toward the bottom. Shared contents follow with a minimum gap; long contents flow to subsequent pages. Inspect unusually long cover fields and contents for pagination.

## Tables

For simple tables, Seminar estimates how much room each column needs from
the text in its cells. Typst measures a sample of long words in the active font,
checks for usable breaks, and reserves space for those words and cell padding.
Seminar distributes the remaining width several ways based on content length
and keeps the candidate with the shortest measured table height. When the best widths are
already close, Seminar prefers equal columns if they meet the same width
constraints and render at the same height or less. Score and date-only columns
stay compact, and date values stay on one line. If the width estimates cannot
fit, Typst uses native automatic columns. The search compares a limited set
of candidates, so unusually long tokens and wide tables can still need review.

Body paragraphs are justified. Table cells use ragged-right text with 3 pt
of padding above and below. Table text favors breaks between words and can
hyphenate when needed. Set `lang` to match the document for appropriate
hyphenation patterns. For example, use `lang: de-DE` for German text.

Set `table-preserve-input-widths: true` to honor Pandoc's column widths.
Tables with spans or complex row headers use Pandoc's native rendering.


Tested with Pandoc 3.9 and Typst CLI 0.15.1. All four shared-cover sample pages, five separate-cover pages, and all three synthetic long-table pages were visually inspected. The layout uses A4 with 25.4 mm on all sides. Body text is 11 pt; fixed text edges of 0.8em and -0.2em plus 0.5em leading yield a nominal 1.5em (16.5 pt) baseline interval for ordinary body lines. In the sample PDF, matching glyphs on two adjacent lines measured 16.5 pt apart. Mixed sizes, equations, inline objects and font fallbacks can increase the interval. Paragraph spacing is 1em; heading block spacing is 1.25em above and 0.55em below. This follows [Typst's leading and text-edge model](https://typst.app/docs/reference/model/par/#parameters-leading), not a claim that `leading: 1.5em` means 1.5 line spacing. The template derives from Pandoc 3.9's default and may need review after upgrades.

### Landscape pages for wide tables

With `--defaults=seminar`, automatic landscape placement is on by default.
In the document's YAML frontmatter, `table-landscape: auto` and
`table-landscape: true` explicitly enable the same behavior. Use
`table-landscape: false` to keep tables in the normal page flow.

Seminar considers long, simple top-level tables with at least four columns. It measures each eligible table at the portrait and
landscape A4 widths using the document's typography. A table gets dedicated
landscape pages only if its portrait layout uses at least 60% of the usable
page height, the wider layout cuts its measured height by at least 25%, and
the estimated number of pages occupied by the table does not increase.

The table can continue across landscape pages with repeated headers. The
document returns to portrait afterwards. Starting a table on a dedicated
page can still increase the document's total page count.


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

`list-placement: back` is the default and puts enabled lists after the bibliography; use `front` to place them after an enabled table of contents and before the text. If you have an appendix and want back lists before it, place the single bibliography marker `::: {#refs}` / `:::` before an explicit top-level fenced Div `::: {.appendix}` containing the appendix. Run `--citeproc` before `list-placement.lua` as the Seminar defaults file does. Back lists with an appendix but without a preceding bibliography marker fail closed. This is a convention choice, not a universal rule: follow your institution's guidance; e.g. [Potsdam](https://www.uni-potsdam.de/fileadmin/projects/germanistik/Informationen/Richtlinien_Hausarbeiten_2023-11.pdf) and [Hamburg](https://www.wiso.uni-hamburg.de/en/fachbereich-sozoek/professuren/busch/02-teaching/02-theses/guideline/style-and-citation-guide-german.html) differ. Review all generated contents and page breaks.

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

Seminar defaults to English title case for headings, contents entries, and
the cover title. For German documents, set `lang: de-DE` (or `lang: de`).
Seminar capitalizes the first letter of each heading, contents entry, and
cover title. Later letters keep their Markdown capitalization, including
German nouns and lowercase conjunctions and adjectives.

You can also set `language: de` or `language: en` in the frontmatter.
When both fields are present, `language` chooses the heading style and
`lang` sets the document locale. With only `language`, Typst also uses
that language for typesetting.

Contents, References, List of Tables and List of Figures are major sections at heading level 1, with the same 16 pt bold dark serif typography. Use `# References {.unnumbered}` in your Markdown, followed by the bibliography marker shown in the sample: the `unnumbered` class keeps that heading unnumbered even if section numbering is enabled. The generated contents and list headings are also unnumbered and excluded from self-inclusion in the contents. Other major document headings should likewise use `#`; use `##` for their subsections. Body text remains 11 pt with 1.5em nominal baseline spacing by default; paragraph spacing is 1em, heading block spacing 1.25em above and 0.55em below. Font availability and mixed-size content change pagination and spacing.
