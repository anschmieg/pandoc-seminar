# LaTeX backend prototype

This is a standalone export command for comparing with Seminar's installed Typst
defaults. It uses Pandoc's LaTeX writer and Tectonic, with A4, 25.4 mm margins and
11 pt Libertinus Serif. Run from the source directory so relative resources
resolve. Tectonic may fetch its TeX package and font bundle on first use.

```sh
poc=/Users/adrian/Projects/pandoc-seminar-latex-poc/experiments/latex
SEMINAR_LATEX_PROFILE="$poc/comparison-profile.lua" \
  "$poc/export" "$source" -o "$scratch/latex.pdf"
pandoc --defaults=seminar "$source" -o "$scratch/typst.pdf"
```

The optional profile is a **trusted local Lua file** keyed by top-level table
ordinal. It supplies relative width weights, explicit landscape sections, the
number of preceding blocks to move into each landscape section, and a
table-specific space reservation in TeX points. The comparison profile contains
layout settings only and is specific to the table order used in the benchmark.
Without a profile, the exporter uses portrait flow and Pandoc's column
allocations as the starting point for automatic compact-column sizing.
Longtable handles repeated headers and breaks between rows.

The tuned exporter uses native LaTeX heading and paragraph pagination. Only
the short table has a space reservation. Removing that reservation while using
native paragraph spacing split the short table across portrait pages 19 and 20.
The existing toggle for measuring Typst's optimizer cost is
`-M seminar-pagination=false`.

## Initial local comparison

These figures describe the first prototype, before the typography changes
below. Both LaTeX modes used the same geometry profile. Six warm exports per
mode in alternating order. Wall time includes Pandoc and
PDF generation. Versions were Pandoc 3.13, Typst 0.15.1 and Tectonic 0.17.0.

| Export | Median | Range | Pages |
| --- | ---: | ---: | ---: |
| Typst, optimizer on | 1.555 s | 1.52–1.56 s | 23 |
| Typst, optimizer off | 0.835 s | 0.78–0.98 s | 24 |
| LaTeX, hints on | 1.305 s | 1.25–1.55 s | 21 |
| LaTeX, hints off | 1.290 s | 1.27–1.35 s | 21 |

Both outputs use six landscape pages across the same three tables. The matrix
and its heading and key start on PDF page 3 in both. The lesson sequence and its
heading start on Typst page 13 and LaTeX page 12. The short table starts whole
on the portrait continuation page, Typst page 22 and LaTeX page 20. The LaTeX
control also kept it whole in this document. The space reservation is an
estimate and provides no general keep-whole guarantee.

The reviewed LaTeX pages have ragged-right table prose, intact date strings in
the series table, and repeated matrix and lesson sequence headers. Table text
needed first-word hyphenation in narrow cells. LaTeX uses different heading
sizes, leading, row rules, cover treatment and landscape footer placement.
Longtable breaks between rows, so a tall row can leave unused space on a page.
These differences affect page count even with matched page geometry and font.

Typst's optimizer cost was 1.86× in this run, within 2.1×. The LaTeX hint
overhead measured the local space reservations with the profile held fixed.

## Tuned prototype

Removed the blanket heading hints, first-word hyphenation override, paragraph
spacing, row stretch, and widow/orphan penalty overrides. Scoped ragged-right
formatting to longtable and rebalanced the widths of the lesson sequence and
short table. On the first page of the sequence, three previously hyphenated
labels now fit unbroken.

The tuned export is still 21 pages with six landscape pages. The matrix and its
key, the lesson sequence heading, and the intact short table are still on PDF
pages 3, 12, and 20. The revised render has no overfull box warnings. The
wide tables still use manual widths and landscape lead-ins, and the short table
uses an estimated space reservation.

In six fresh alternating exports, the tuned LaTeX median was 1.265 s
(1.23–1.39 s) and the installed Typst median was 1.535 s (1.48–2.53 s).
The LaTeX times include the typesetting and export with the manual profile
already supplied.

## Content-aware compact columns

The allocator runs by default. It estimates space
for short body values and individual header words at the wrapper's 11 pt A4
geometry. It distributes the remaining width using the existing relative
weights. Complex tables, tables with no mix of compact and flexible columns,
and cases where compact columns would take over 65% of the content width keep
their existing allocations. The matrix and lesson sequence keep their manual
widths in this test. Orientation and lead-in placement still come from the
profile.

The public example exports with the allocator enabled. A synthetic mixed table
kept both date formats and a wide uppercase status label intact. On the local
regression, two tables changed widths. The dates stayed intact, though a date
column heading showed a less desirable wrap. LaTeX retained 21 pages and six
landscape pages. The three placement checks passed on PDF pages 3, 12, and 20.
The optimized Typst comparison retained 23 pages and six landscape pages.
Rendered table prose stayed ragged-right, matrix and lesson sequence headers
repeated, and LaTeX reported no overfull boxes.

Four alternating runs per mode, before the allocator became the default,
yielded these median wall times.

| Mode | Median |
| --- | ---: |
| LaTeX with content-aware widths | 1.265 s |
| LaTeX with manual widths | 1.260 s |
| Typst with optimizer | 1.560 s |
| Typst without optimizer | 0.815 s |

The LaTeX figures isolate width selection with orientation and lead-ins held
fixed. Typst's measured pagination overhead was 1.91×, within 2.1×.

Next question. Can the default landscape decision conservatively select the same
sections and keep their lead-ins attached, with the current profile as a
control and portrait tables retained where rotation offers little benefit?

## Quoted and bracketed phrases in table cells

Spaces inside quoted phrases and matched parentheses, brackets or braces carry
a finite TeX line-break penalty. The rule recognizes Pandoc quote nodes and
literal curly quotes and guillemets. It works across inline formatting and
with nested phrases. It preserves ordinary spaces, and long phrases can still
wrap or hyphenate. The ragged-right table setting allows a little more slack
at the line end so TeX can take an earlier break.

The public example and a synthetic table with short, long, nested, formatted
and unbalanced phrases exported successfully. The local lesson plan breaks
before the durations on pages 13 and 14, with 21 total pages, six landscape
pages and all three placement checks passing. No overfull boxes were reported.
The quotation fixture also verified contractions and standalone apostrophes,
with narrow columns still able to split quoted phrases where necessary.
