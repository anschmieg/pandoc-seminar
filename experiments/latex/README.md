# LaTeX backend prototype

This is a standalone export command for comparing with Seminar's installed Typst
defaults. It uses Pandoc's LaTeX writer and Tectonic, with A4, 25.4 mm margins and
11 pt Libertinus Serif. Run from the source directory so relative resources
resolve. Tectonic may fetch its TeX package and font bundle on first use.
Use Pandoc 3.14 or newer for clickable links in tables with multiple footnotes.
[Pandoc 3.14 release notes](https://github.com/jgm/pandoc/releases/tag/3.14)

The prototype targets general academic and semi-academic writing. The lesson
plan is one regression case. Its column widths, roles, table order, and page
count belong to that benchmark. Promote a table behavior into the defaults
only after checking the public example, ordinary portrait tables, and
fixtures with different table content and column order. Prefer native
LaTeX behavior wherever those checks pass.

```sh
poc=/Users/adrian/Projects/pandoc-seminar-latex-poc/experiments/latex
SEMINAR_LATEX_PROFILE="$poc/comparison-profile.json" \
  "$poc/export" "$source" -o "$scratch/latex.pdf"
pandoc --defaults=seminar "$source" -o "$scratch/typst.pdf"
```

The optional profile is a JSON object keyed by top-level table
ordinal. It supplies relative width weights, explicit landscape sections, the
number of preceding blocks to move into each landscape section, and a
table-specific space reservation in TeX points. The comparison profile contains
layout settings only and is specific to the table order used in the benchmark.
The exporter parses the JSON as data.
Without a profile, the exporter estimates which tables benefit from landscape.
It checks short candidates with TeX before rotating them. It uses Pandoc's
column allocations as the starting point for compact-column sizing.
For simple fixed-width tables, TeX can select a shorter
allocation after measuring the current widths and alternatives. It retains a
current layout that fits on one page without cell overflow.
Longtable handles repeated headers and breaks between rows.

The tuned exporter uses native LaTeX heading and paragraph pagination. The
comparison profile preserves the original fixed reservation for its short
table as a control. Removing it in the first prototype split the short table
across portrait pages 19 and 20.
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

## Automatic landscape and lead-ins

The exporter estimates wrapped row heights at both A4 widths for regular
tables with at least four columns. It rotates a table when the estimated
height falls by at least 28% and the estimated table page count stays at or
below the portrait count. A nearby heading can move with up to two short
intervening paragraphs. The profile can pin orientation and lead-ins for
controlled comparisons. A table with an explicit short-table reservation
stays portrait unless the profile specifies landscape.

The public example stayed portrait. A synthetic document kept its compact
table portrait and moved the wide table, heading, and introductory paragraph
onto one landscape page. That fixture incurred a 0.14 pt alignment warning
from rounding equal column fractions. The local lesson plan had no overfull
boxes in the matched comparison.

With the comparison weights and short-table reservation held fixed, the
automatic decisions produced identical TeX to the manual control. Both had
21 pages, six landscape pages, and placement checks on PDF pages 3, 12, and
20. Optimized Typst used 23 pages and the same six landscape pages, with the
corresponding checks on pages 3, 13, and 22. The LaTeX table headers repeated,
and visual inspection found no new overlap or typography changes against the
manual control.

Four alternating local runs per mode gave median wall times of 1.295 s for
automatic LaTeX orientation and 1.285 s for the manual LaTeX control.
Optimized Typst took 1.560 s, or 1.94× its 0.805 s unoptimized median and within
the 2.1× limit.

Running entirely without the comparison profile selected two additional
tables, produced 26 pages, and emitted overfull warnings. The estimated row
heights depend on column allocation, so the matched result verifies
orientation and lead-in placement with the comparison weights. It does not
establish profile-free equivalence.

## Measured short-table reservation

For simple portrait tables with up to six body rows, the exporter measures a
scratch tabular using Pandoc's column preamble, rows, and LaTeX spacing. If the
result is under 60% of the page's text height, it reserves that measured space
before the original longtable. The cutoff avoids moving near-page-sized tables
wholesale. Tall tables and tables with captions, spans, or content that could
have side effects during measurement fall through to ordinary longtable flow.

A synthetic short table near a page boundary moved all six rows together;
the same fixture without a reservation split after two rows. A six-row table
with taller cells still flowed across three pages with repeated headers. The
public example compiled with no overfull boxes.

On the local lesson plan, removing the fixed reservation and using measured
space yielded identical laid-out text to the comparison control. LaTeX
retained 21 pages and six landscape pages and passed the placement checks on
PDF pages 3, 12, and 20. Matched optimized Typst retained 23 pages and the same
six landscape pages. Matrix and sequence headers repeated, and no new overlap
or typography changes were seen in the LaTeX comparison.

Four alternating runs gave median times of 1.315 s for measured LaTeX and
1.335 s for the fixed-control LaTeX run. Typst took 1.525 s with optimization
and 0.805 s without, for 1.89× overhead against the 2.1× limit.

## Tall rows with paragraph boundaries

When a regular row with known column widths is estimated to exceed a page,
partition its cells at existing paragraph boundaries. The continuation rows
retain column alignment and keep each cell's paragraphs in order. The table
header can then repeat through ordinary longtable pagination. A table with
spans or row-header columns, a row with other block types, or an individual
paragraph estimated to exceed the page height falls through to the existing
renderer. The height estimate uses the wrapper's font size and page geometry
and can differ from actual LaTeX line wrapping.

A synthetic oversized row had 20 marked paragraphs. The previous renderer
showed seven markers in its PDF. The new output showed all 20 once in order
across four pages, with its column headers repeated and the following row
present. The public example also compiled without overfull boxes.

On the local lesson plan, laid-out text matched the previous LaTeX export.
The three placement checks passed at PDF pages 3, 12, and 20, with 21 total
pages and six landscape pages. Optimized Typst used 23 pages with the same
landscape choices. Four alternating runs yielded medians of 1.295 s for
updated LaTeX, 1.290 s for the previous filter, 1.585 s for optimized Typst,
and 0.815 s for Typst without optimization. Typst overhead was 1.94×, within
the 2.1× limit.

## Tall rows with a single oversized paragraph

The row splitter now falls back to breaks at existing spaces when one
paragraph is estimated to exceed a page. It prefers a sentence end near the
cut, keeps inline nodes whole, and reapplies emphasis or bold when either
style surrounds the entire paragraph. Unbreakable inline nodes, such as a
single enormous code span, still require another fallback.

The plain and fully italicized synthetic paragraphs each retained all 20
markers and 160 sentences in order, followed by the next row. Both repeated
the table header on every continuation page. The previous renderer showed
nine markers and 65 complete sentences in the plain fixture. Neither new
fixture had overfull boxes. The public example also compiled.

The local lesson plan matched the previous LaTeX layout and passed all three
placement checks. LaTeX retained 21 pages and six landscape pages and the
matched Typst export had 23 pages and the same six landscape pages. Four
alternating runs gave medians of 1.390 s for updated LaTeX, 1.350 s for the
previous filter, 1.590 s for optimized Typst, and 0.850 s for Typst without
optimization. The Typst overhead was 1.87×, within 2.1×.

## Native-first tall-row audit

The character estimate now screens candidates for a TeX measurement. It
does not determine whether to split. For a simple portrait table with one
candidate row, the exporter measures that row and its header and rules using
the same column preamble and paragraph settings as the original. It only
chooses the continuation version if the measured box exceeds the page's text
height. Landscape tables and tables with multiple candidates or complex
content use native flow. This is a conservative fallback, so clipping can
still occur outside the measured cases.

The 52-marker fixture was selected by the old estimate, but TeX measured it
at 678.61 pt against a 700.51 pt text height. The gated output matched the
native one-page layout exactly. The 65-marker fixture measured 841.81 pt.
Native flow displayed 58 markers; measured continuation displayed all 65
in order with headers on both pages. Run the synthetic regression with
`uv run --no-project python experiments/latex/tests/test_measured_row.py`.

The local lesson plan required no tall-row probes and matched the previous
LaTeX layout. The three placement checks passed at PDF pages 3, 12, and 20.
LaTeX had 21 pages and optimized Typst had 23, with six landscape pages each.
Repeated headers and table typography remained intact and no overfull boxes
were reported. Reverting the custom ragged-right slack in a separate control
restored two undesirable duration breaks, so this pass kept that setting.

Four alternating exports gave medians of 1.470 s for measured LaTeX,
1.440 s for LaTeX without a tall-row fallback, 1.775 s for optimized Typst,
and 0.955 s for unoptimized Typst. Typst overhead was 1.86×, within 2.1×.

Next question. Can the ragged-right adjustment be scoped to cells where
native spacing produces the demonstrated break, while preserving the general
preference for breaks outside quoted and bracketed phrases?

## Export-time audit

The exporter uses Tectonic 0.17.0. In five interleaved runs on the local
lesson plan, the first prototype and current exporter both had a 1.31 s
median (1.25–1.57 s and 1.27–1.45 s respectively). Both produced 21 pages.
Producing standalone TeX without invoking the engine took 0.18 s median.
The current exporter with the fixed short-table reservation was 1.30 s.
These same-session results show that the engine dominates the runtime and
do not establish a slowdown from the layout changes.

Tectonic reran TeX when the auxiliary file changed. Forcing one pass dropped
the median to 0.80 s. The local lesson plan had the same laid-out text, but
that pass warned about table column widths, labels and PDF page labels, and
the public example lost its table of contents entries. Keep normal reruns.

In a direct Tectonic probe, preserving intermediates in a scratch directory
reduced an unchanged rerun from 1.19 s to 0.66 s. With a heading edit, Tectonic
detected changes and reran, and the final laid-out text matched a clean build
of that edit. This is a potential speedup for repeated drafts, separate from
first-export performance. Persistent auxiliaries would need document-local
storage and isolation between concurrent exports. This audit leaves the
exporter unchanged.

## Scoped ragged-right slack

Ordinary table prose again uses ragged2e's default line-end stretch. The
additional stretch is applied only where the exporter found a breakable
space inside a quoted or bracketed phrase and the cell is already ragged
right. Centered and right-aligned cells retain their alignment settings.
The same adjustment applies inside the scratch table measurements.

The public example compiled and the measured-row regression passed. The
synthetic fixture kept both durations together and retained the quoted phrases
in left-aligned and centered cells. The local lesson plan kept both duration
breaks and all three placement checks. LaTeX retained 21 pages and six
landscape pages, matching the table-wide control's page count and orientation.
Optimized Typst used 23 pages and the same six landscape pages. The reviewed
tables retained repeated headers and showed no overlap or overfull boxes.

Four alternating runs gave median times of 1.345 s for scoped LaTeX,
1.350 s for the table-wide control, 1.695 s for optimized Typst, and 0.845 s
for unoptimized Typst. Typst overhead was 2.01×, within 2.1×.

Next question. Which profile-free table widths cause the observed overflow
or unnecessary rotation in the local regression, and which of those can
Pandoc or LaTeX handle with native column allocation?

## Profile-free width audit

With landscape choices pinned and only Pandoc's native widths, the local
export had 31 pages, including 16 landscape pages. Pandoc assigned the matrix
prose column about 6% of the width, resulting in eight distinct overfull
boxes up to 68.64 pt wide. The existing compact-column allocator removed
those warnings and reduced the same orientation control to 24 pages (nine
landscape). Evaluating automatic orientation using the fitted compact widths
did not improve the profile-free result, so that experiment was discarded.

The remaining overfull warnings in the profile-free render came from
rounding equal column fractions. For example, seven fractions of 1/7 round
to 0.1429 each in the LaTeX writer. The exporter now absorbs only the
rounding excess in the widest column, leaving widths alone when the rounded
fractions already fit. This removed the alignment warnings in the six-column
landscape fixture and the profile-free regression. The public example
compiled and the measured-row regression passed.

Profile-free LaTeX still produced 26 pages and 11 landscape pages after the
correction. With the full comparison profile, LaTeX still matched the
previous layout at 21 pages and six landscape pages and passed all three
placement checks. Optimized Typst used 23 pages and six landscape pages.

Four alternating runs gave profile-free LaTeX medians of 1.315 s after and
1.310 s before the correction. Optimized Typst took 1.590 s against 0.855 s
unoptimized, for 1.86× overhead within the 2.1× limit. The timing control for
LaTeX isolates the rounding change; profile-free geometry differs from Typst.

Next question. The lesson-sequence table retains equal Pandoc widths without
the comparison profile and takes six landscape pages instead of three.
Can a native LaTeX column-allocation control reduce that count, without a
new document-specific sizing rule?

## Native tabulary allocation control

Tested [tabulary](https://ctan.org/pkg/tabulary), which allocates width in
proportion to natural cell widths. A local TeX probe measured the exact lesson
sequence cells with its `L` columns, then transferred the measured fractions
to the existing longtable. This kept the actual pagination and header behavior
constant. A second probe used tabulary's built-in 50 pt minimum. The probes
changed only the seven-column sequence table. The other tables, orientation,
lead-ins, font, margins and short-table handling were held fixed.

| Allocation for the sequence | Sequence pages | Document pages | Overfull boxes |
| --- | ---: | ---: | ---: |
| Equal Pandoc widths | 6 | 24 | 0 |
| Native tabulary defaults | 3 | 21 | 34 |
| Tabulary with 50 pt minimum | 4 | 22 | 5 |
| Manual comparison widths | 3 | 21 | 0 |

Native tabulary assigned about 17 pt to the time column and 31 pt to the
phase column. The render showed overlap, with an overfull box as wide as
41.20 pt beyond its cell width. The minimum improved those two allocations
but still showed overflow of up to 21.83 pt and added a landscape page.
All cases retained the matrix lead-in, the sequence heading, and the intact
short table. The matched Typst comparison used six landscape pages and
23 pages total. The manual profile remains the usable LaTeX control.

Four interleaved direct TeX renders had medians of 1.160 s for equal widths,
1.190 s for unmodified tabulary widths, 1.160 s with the minimum, and 1.125 s
for the manual profile. These LaTeX figures exclude Pandoc and the separate
width probe. The corresponding end-to-end Typst medians were 1.690 s
optimized and 0.825 s unoptimized (2.05×, within 2.1×).

This test leaves the exporter unchanged. Next question. Can TeX measure
usable lower bounds for compact labels and time ranges and preserve the
benefit of content-based allocation on the other columns?

## Tabulary with measured lower bounds

Held all tables except the lesson sequence fixed. In a separate local probe,
typeset the exact cells with the same font and ragged-right settings at 2 pt
increments. The lowest tested widths without overflow were 32, 72, 46,
84, 48, 64, and 86 pt. Applied those as column floors, allocating the
remaining space in proportion to tabulary's natural weights. This removed
the overfull boxes, but the time column could still break inside a duration.
Measuring the complete duration as a TeX box gave a 44 pt lower bound for
that column.

The measured combination, including the duration bound, retained both
duration breaks and produced four sequence pages (22 total) with no
overfull boxes. The equal-width control took six sequence pages (24 total)
and the manual profile took three (21 total). The measured PDF repeated the
sequence header and retained the matrix lead-in, the sequence heading, and
the intact short table. The optimized Typst control had 23 pages and six
landscape pages. The extra landscape page in the measured variant comes
from the lesson sequence.

For four interleaved direct TeX builds, the measured variant took a median
1.125 s after the widths were supplied, and the manual control took 1.150 s.
These times exclude Pandoc and measurement. The scratch measurement sweep
alone took 1.73 s in one direct engine run. Optimized Typst took a median
1.585 s end to end against 0.820 s unoptimized (1.93×, within 2.1×).

This test leaves the exporter unchanged. A useful follow-up would be to
inspect which rows set the page breaks at the measured widths, and test
a small number of TeX-measured width exchanges against those rows. The
full sweep is a diagnostic rather than a candidate for routine export.

## Height-guided width exchange

Measured the eight body rows of the four-page sequence using TeX boxes at
the fitted widths. The fifth column, which holds teacher prompts, set the
height of seven rows, including a tie. The fourth column did not set the
height of any row. Transferring 20 pt from the fourth column to the fifth
reduced the combined measured height of the first three rows from 434 pt
to 355 pt, before header and row-rule spacing. The donor stayed above its
previously measured minimum width.

The 20, 30 and 40 pt transfers all reduced the sequence from four pages
to three, with no overfull boxes. The smallest tested transfer preserved
both duration breaks and all three placement checks. The output had
21 pages, six landscape pages and repeated headers. That matches the page
count and orientation of the manual LaTeX control. Optimized Typst used
23 pages with the same six landscape pages.

Across four interleaved direct TeX builds, the 20 pt variant took a median
1.100 s. The measured-width starting point and manual profile both took
1.105 s. These times exclude Pandoc and the separate probes. End-to-end
Typst medians were 1.530 s with optimization and 0.800 s without, for
1.91× overhead within the 2.1× limit.

The exporter still uses its existing defaults. The tested transfer is
specific to this table. Before automating any exchange, test whether TeX
measurements can select the responsible column and a useful transfer amount
on structurally different tables, including one where the correct outcome
is to keep the original widths. Compare the public example and check whether
the results justify the cost of the probe.

## Corpus smoke test and width-exchange generalization

The public academic example, the original public thesis summary, and a
static Quarto introduction exported without overfull boxes. Two further
academic Markdown documents exported successfully with overfull warnings.
The full thesis converted from HTML and a static Quarto methodology chapter
both failed on math handling. The same errors reproduced with plain
Pandoc/Tectonic. The converted thesis needs valid Markdown math delimiters;
the methodology chapter needs its math markup and bibliography checked in
its original Quarto project. These two conversions are currently unsuitable
as PDF regression fixtures. No analysis code ran.

A scratch width-exchange trial used identical rules on a three-column
portrait table and a five-column landscape table. It nominated the most
frequently height-limiting column from measured TeX rows and chose a donor
that never set row height. That selected column 2 in portrait and column 4
in landscape. Two fixed diagnostic transfers (22 and 44 pt) preserved all
row markers and produced no overflow, but both tables remained two pages
in every variant. An already-fitting one-page fixture kept its original
widths and skipped the probe. The probes cost about one second per table
before any candidate render.

Automatic exchange remains out of the exporter. The successful local width
transfer did not establish a general page-count benefit, and the extra
probe cost is material. The local lesson plan still passed its three
placement checks at 21 pages and six landscape pages with the comparison
profile. Optimized Typst used 23 pages and the same six landscape pages.
No exporter behavior changed, so no additional performance comparison was
needed in this run.

Next question. What causes the overfull boxes in the successfully rendered
academic corpus cases, and can those cases be fixed with native TeX settings
or source preparation? Keep the current width policy unless a broader
comparison demonstrates a clear benefit.

## Derived fixtures with malformed math excerpts removed

The local corpus now points to derived Markdown copies of the archived thesis
and static methodology chapter. The copies omit only the surrounding blocks
that contain raw math commands outside math mode: one block in the thesis
and three in the methodology chapter. The source files are preserved. Normal
Pandoc math nodes, including all 23 in the methodology chapter, remain in
the fixtures.

Both copies render with plain Pandoc/Tectonic and with the LaTeX prototype,
without a special math filter or Quarto code execution. The prototype
produces 22 and 6 pages respectively. Both still have overfull warnings, and
the static methodology copy lacks one bibliography entry. These are useful
layout fixtures, with that citation limitation recorded in the local corpus.

## Corpus overflow audit and displayed code

Matched Pandoc/Tectonic controls reproduced visible overflow in the repaired
thesis and methodology fixtures and both Nextcloud academic documents.
The full thesis includes an oversized table alignment. The two shorter
academic documents have table-cell overflows of up to about 14 and 33 pt.
In the methodology fixture the dominant problem is displayed verbatim,
with lines reaching about 243 pt beyond the available width. That case
was independent of the table sizing and pagination filters.

The LaTeX preamble now uses [fvextra](https://ctan.org/pkg/fvextra) to wrap
displayed plain and syntax-highlighted code at spaces. It does not change
inline code or enable arbitrary breaks within a token. The synthetic
regression confirms both types retain their end markers with no overfull
boxes; before the change both end markers were outside the visible page.
The methodology fixture remained six pages and went from 22 distinct
overfull warnings to two. The remaining warnings are outside verbatim.
The public example compiled and both regression tests passed.

The lesson plan retained the same laid-out text, 21 pages, six landscape
pages and all three placement checks. Optimized Typst used 23 pages and
six landscape pages. Across four interleaved exports, LaTeX medians were
1.310 s with code wrapping and 1.295 s without it. Typst medians were
1.575 s with optimization and 0.800 s without (1.97×, within 2.1×).

Next question. Can the oversized table alignment in the thesis be traced to
a specific construct in the HTML-derived Markdown, and can native column
allocation handle a minimal reproduction? Compare with the table-cell
overflows in the original academic Markdown before changing table defaults.

## Natural-width tables inside converted document sections

The two widest tables in the derived thesis are captioned five-column
tables nested in Pandoc Divs. All columns have default width. Pandoc
writes natural-width left/right-aligned columns, so the long column
headings do not wrap. The current top-level sizing pass never reaches these
tables. Native Pandoc/Tectonic reproduces the alignment overhang, up to
211.68 pt. This is separate from the two original academic Markdown cases,
where the cells already have paragraph widths and individual lines exceed
their assigned cell widths.

In a scratch control, giving only the two thesis tables equal paragraph
widths eliminated the alignment overflows and reduced the largest remaining
warning to 30.98 pt. Applying the existing compact-column allocation to
those same nested tables reduced the largest remaining warning to 14.14 pt.
All variants were 22 pages. Visual inspection confirmed that the table
headings and body now stay inside the page. A captioned five-column
synthetic Div fixture reproduced 114.49 pt of natural-width overflow;
explicit equal paragraph widths cleared it. The compact allocator alone
did not act on that fixture because all columns were classified compact.

The exporter is unchanged. The next comparison is an actual-width TeX
probe for eligible natural-width tables, with a wrapping fallback only when
the native table exceeds its local line width. Verify that a fitting
captioned table retains its native layout and that the caption and its
references appear once. Keep the separately bounded-cell warnings as a
different regression case.

## Measured fallback for nested natural-width tables

For simple natural-width tables directly inside section Divs, TeX measures
the native table alignment against the local line width. Only measured
overflow activates wrapping columns. The wrapping branch reuses the compact
allocator when applicable and otherwise uses equal paragraph widths.
Captions and identifiers are omitted from the probe and remain on the
chosen table; tables with explicit widths or unsupported content keep their
existing path.

A synthetic fitting table matched native laid-out text. Its overflowing
counterpart wrapped with no overfull boxes, kept its final numeric cell,
and emitted one caption and a resolved reference. All four regression
tests passed. The derived thesis kept 22 pages and lost both table-wide
alignment overflows. Some cell and prose warnings remain, the largest
about 14 pt. The public example and LISS methodology fixture compiled.

Four interleaved thesis exports had medians of 1.505 s with the fallback
and 1.455 s in the previous control. The local lesson plan remained
21 pages with six landscape pages and all three placement checks passed.
Optimized Typst used 23 pages with the same six landscape pages. The
Typst-only timing median was 1.745 s optimized and 0.825 s unoptimized
(2.12× in this run, slightly above 2.1×); the Typst code was unchanged.

Next question. The original academic Markdown still has visible overflow
inside already-wrapped cells. Identify a minimal case and compare native
TeX breaking behavior before adjusting any column widths or hyphenation
defaults.

## First-word breaks in bounded table cells

Both original academic Markdown fixtures reproduced their cell-level
overflows at equivalent geometry with native Pandoc/Tectonic. All four
technology-report warnings began at the first word of a bounded cell
paragraph, with overflow up to 33.25 pt. A diagnostic first-word break
opportunity removed all four; allowing more stretch did not help.

TeX now compares the actual width of the leading word, including its
bold or italic style, to the cell's line width. Only if the word is too
wide does it add the normal TeX first-word hyphenation opportunity. Other
words and cells still use ordinary TeX breaks. The synthetic regression
confirmed that the same headings and cells overfill without the measured
fallback, and fit with it.

The technology report lost its four width warnings but grew from five to
six pages as the words wrapped. The economics term paper retained six
warnings and its existing layout; the conservative fallback does not
solve that separate case. The public example compiled and the regression
suite passed. With the comparison profile, the lesson plan retained
21 pages, six landscape pages and all three placement checks. Both
duration breaks were preserved.

Four alternating runs gave median lesson-plan export times of 1.340 s with
the fallback and 1.305 s in the preceding LaTeX control. Typst medians
were 1.545 s optimized and 0.810 s unoptimized, for 1.91× overhead within
2.1×. The installed default and its checkout were not changed.

Next question. The economics table still includes narrow threshold and
range cells with residual overflow. Determine which are source-level
unbreakable sequences and whether native inline math or normalization of
the source tokens can fix them without automatic width changes.

## Bounded ID and threshold columns

The six remaining warnings in the economics term-paper fixture come from
one table with source-provided relative widths. Two narrow columns are
about 17.5 and 23.3 pt after padding. The first is too narrow for its
heading and four short alphanumeric IDs. The other warning is the
second column's heading within that pair, rather than a numeric value
that needs a different line-breaking rule. Native Pandoc/Tectonic
reproduced all six warnings at matched geometry.

In a local JSON fixture derived from that Markdown, changing numeric
thresholds to inline LaTeX math left the warnings and page count unchanged.
A separate source-width control transferred about 24 pt from the wide
prose column to the two narrow columns, without modifying their content.
That removed all six warnings in both the prototype and native LaTeX,
with ten pages in each case. The controls support correcting the input
widths where they are known rather than adding a backend rule for
inequalities or alphanumeric IDs. No original source or default changed.

The public example compiled and the local lesson plan passed the three
placement checks at 21 pages and six landscape pages. Optimized Typst used
23 pages with the same six landscape pages. No exporter change was
benchmarked in this run.

Next question. The methodology fixture still has a long monospaced sequence
outside a displayed code block. Check whether it is genuinely inline code
or raw markup, and compare native line breaking in a minimal fixture before
considering any change to inline prose typography.

## Static Quarto fence normalization

The methodology fixture had two remaining overfull paragraphs after
displayed code wrapping. One was code rendered as prose with a literal
closing fence. Plain Pandoc Markdown did not recognize the original Quarto
chunk openers. In a separate local fixture derived from the original
source, normalized the three language fences to Pandoc class syntax,
added blank lines around them, and applied the previous malformed-math
cleanup. The corpus manifest now prefers that fixture and retains paths
to the original Quarto file and previous copy.

The normalized fixture exposes three code blocks instead of one, restores
a fifth table and two valid math nodes, and removes the 28.44 pt overflow
from code rendered as prose. No Quarto code was executed. It still renders
in six pages, with one 57.60 pt warning associated with bold inline code.
Plain Pandoc/Tectonic reproduces that warning after normalization. Scratch
controls adding breaks at inline code spaces, using ordinary spaces, and
allowing emergency stretch did not remove it. The missing bibliography
entry also remains. The exporter was not changed.

The public example compiled and the local lesson plan passed the matrix,
sequence heading, and short-table checks. With matched landscape choices,
LaTeX retained 21 pages and six landscape pages and optimized Typst had
23 pages with the same six landscape pages. There was no exporter change
to benchmark in this run.

Next question. Isolate the bold inline-code sequence in a synthetic
paragraph and test whether a standard LaTeX inline verbatim command
preserves the literal code and formatting while avoiding the overflow.
If a native treatment does not generalize, prefer presenting longer
examples as display code during source preparation.

## Inline code and a display-code corpus control

The remaining methodology warning is in ordinary prose next to two
genuine bold Pandoc Code nodes. A synthetic paragraph with comparable
code calls and bold formatting fit with Pandoc's standard LaTeX output.
On the original fixture, fvextra's inline Verb with space breaks left the
57.60 pt warning. Allowing punctuation breaks removed it, as did allowing
arbitrary breaks in a separate control. This is too little evidence to
replace Pandoc's inline code writer across headings, links, and prose.

A local source-preparation variant promotes the two example calls to
displayed code without changing their text or executing them. It renders
in six pages with no overfull boxes. The private corpus manifest now lists
it alongside the inline version so both remain available. No original
source or exporter default changed.

The public example compiled and the local lesson plan passed the matrix,
sequence heading, and short-table checks. With matched landscape choices,
LaTeX retained 21 pages and six landscape pages and optimized Typst had
23 pages with the same six landscape pages. No exporter change was
benchmarked in this run.

Next question. Run a profile-free corpus acceptance comparison, separating
defects that affect ordinary academic documents from the remaining
lesson-plan-specific width decisions. Identify a migration blocker only
where both a visible problem and a representative input reproduce it.

## Acceptance and migration decision

Keep Typst as the installed default and retain the LaTeX prototype on its
feature branch. The current LaTeX defaults do not yet meet the profile-free
layout goal. The comparison profile remains a control rather than an
author-facing requirement to adopt.

Without a layout profile, LaTeX compiled all ten corpus inputs, including
the public example and two variants of the same methodology source. Five
had remaining overfull boxes. The public example, thesis summary, static
introduction, displayed-code methodology variant, and technology report
were warning-free. The other cases included bounded table cells, inline
code, and Quarto chunk syntax rendered as prose. The results and conclusion
warnings largely reproduced in Pandoc/Tectonic controls. The static Quarto
checks did not execute analysis code. Typst compiled eight inputs; the
converted thesis had a Typst content-type error and the exported term paper
had unresolved labels. Neither backend cleared every corpus check.

On the matched lesson-plan comparison, LaTeX used 21 pages, optimized Typst
used 23, and both used the same six landscape pages. The three key placement
checks passed in both. Without the profile, LaTeX used 26 pages and eleven
landscape pages. The time sequence took six landscape pages instead of
three, and the short table rotated rather than continuing on a portrait
page. That difference remains visible despite the fixes for clipping and
small alignment warnings. The broader width-transfer trial did not produce
a page savings across other table shapes, so it remains diagnostic only.

In four interleaved timing runs, median end-to-end times were 1.365 s for
profile-free LaTeX, 1.375 s for LaTeX with the comparison profile, 1.560 s
for optimized Typst, and 0.855 s for Typst without optimization. The Typst
overhead was 1.82×, within 2.1×. Profile-free LaTeX used different page
geometry, so only the matched LaTeX timing is a like-for-like comparison.
Neither backend had a timing result that changes the migration decision.

Pause the recurring experiment here. Reopen it if we have a general
profile-free solution that can preserve appropriate portrait and
landscape choices on the regression layout and clear meaningful corpus
failures without author-specific width profiles. All private fixtures and
benchmark outputs stay local.

## Data-only comparison profile

The benchmark profile now uses JSON. The keys are quoted top-level table
ordinals. Existing scratch Lua profiles must be converted to JSON before
use with the prototype. The exporter rejects Lua input and invalid width
values instead of executing a profile.

On the local lesson plan, the Lua and JSON controls produced byte-identical
standalone TeX. The profile-free TeX was also byte-identical across the
change. The JSON control rendered at 21 pages and six landscape pages;
the automatic export remained 26 pages and eleven landscape pages. The
public example compiled without a profile. No layout defaults or migration
criteria changed.

## Profile-free measured width trial

Started from the ordinary export with no JSON profile. A scratch TeX probe
measured the cells of eligible fixed-width tables at their current widths
and at widths one or two steps (22 or 44 pt) smaller and larger. It used the
wrapped cell heights and overflow diagnostics to nominate a single donor and
recipient per table. It proposed a transfer only if the measured cells did
not overflow and the estimated table needed fewer pages. A real render
checked the proposed result. Those probe steps were diagnostic values, not
exporter settings.

The probe selected one transfer in the lesson plan: a 44 pt exchange from
the time column to the long prompt column. Applied to the profile-free TeX,
this shortened the lesson sequence from six to four landscape pages. The
full output went from 26 pages and eleven landscape pages to 24 pages and
nine landscape pages. It had no overfull boxes and retained both tested
duration breaks. The short table still rotated, so the profile-free
candidate did not meet the placement or orientation target. For comparison,
the hand-tuned profile used 21 pages and six landscape pages and optimized
Typst used 23 pages and six landscape pages.

The public example had no eligible table. The static displayed-code
methodology variant, the synthetic portrait table, the reordered landscape
table, and a table that already fit all kept their original widths.
The probe took 1.09 s for the lesson plan and roughly 0.9 s per probed
fixture. Across four interleaved direct TeX builds, the default layout
took a median of 1.170 s and the candidate took 1.145 s, excluding the
probe and Pandoc. Optimized Typst took a median 1.685 s against 0.785 s
without the optimizer, or 2.15× against the 2.1× limit in this run.

The trial improves the unaided result on one document so far. The
measurement cost and lack of a measured benefit on another document keep
it out of the default exporter. The next independent question is whether
the short-table rotation can be avoided by comparing actual portrait and
landscape fits before any width transfer, while still rotating genuinely
wide tables.

## Measured portrait fit before rotation

Measured each automatically rotated table as a native TeX tabular at both
A4 text widths, using the existing allocator separately at each width.
The trial kept a table portrait if its measured box fit within one
portrait text block and TeX reported no overfull boxes. This measures a
table with one header and footer. It does not predict where a multipage
longtable will break or how much space surrounding prose will need. The
resulting export used only the orientation choices from the probe, with
ordinary lead-in placement, column allocation, and short-table handling.

On the lesson plan, three of five rotation candidates fit in portrait.
Moving each of those three back to portrait individually saved one page.
Applying all three results together reduced the export from 26 pages
(11 landscape) to 24 pages (8 landscape). The matrix heading and scoring
key stayed with the matrix on page 3. The lesson sequence heading moved
with its landscape table to page 12. The short table, including all its
rows, stayed on portrait page 23. The matrix and sequence headers repeated
on their continuation pages. TeX reported no overfull boxes in the trial
export, and the PDF word boxes showed no substantial overlap or extension
past the page edges. The font set was unchanged from profile-free LaTeX.
Both duration phrases still broke internally, as in the profile-free
baseline. They stayed whole in the matched LaTeX control, which uses
different column allocations.

The matched LaTeX control still used 21 pages (6 landscape), with the
three placement checks on pages 3, 12, and 20. Optimized Typst used 23
pages (6 landscape), with those checks on pages 3, 13, and 22. The
portrait-fit trial kept the final table portrait and the lesson sequence
still needed six landscape pages. Those geometry differences limit a
direct page-count comparison with Typst.

The public example, the synthetic portrait and already-fitting tables,
the original Markdown thesis summary, static LISS methodology with
displayed code, and the technology report had no automatic rotation
candidates. The reordered landscape fixture retained its two landscape
pages. Its measured portrait box was 1,263 pt and needed more than one
portrait page. The static LISS export did not execute analysis code.

Four interleaved end-to-end runs gave median times of 1.280 s for
profile-free LaTeX and 1.305 s for the orientation trial with the measured
choices supplied in advance. The separate batched Tectonic probe took
1.16 s by itself. Optimized Typst took 1.495 s against 0.755 s with
pagination optimization disabled, or 1.98× against the 2.1× limit.

The portrait-fit test stays diagnostic. Its extra TeX invocation is
nearly as expensive as the export, and the measurable page savings have
so far come from one document. The next question is whether portrait
fit can be checked during a normal Tectonic export while retaining
TeX's overflow diagnostics and ordinary longtable breaks. Keep the
Typst default and leave the recurring experiment paused.

## Reusing orientation measurements across normal TeX passes

The scratch exporter measured the portrait tabular before its lead-in,
applied the choice immediately, and wrote the table ordinal and choice
to the current export's .aux file. The next TeX pass read and rewrote
the same choice and skipped the probe. Tectonic ran twice for both the
lesson-plan baseline and the trial. Its trace verified that the first
pass measured all five eligible tables and the second reused all five
choices. A control made the same measurements on every pass for timing.

The first-pass trial reproduced the earlier separate-probe result,
including identical PDF text and word-box geometry. It used 24 pages
with eight landscape pages, down from 26 with eleven. The matrix and
its lead-ins stayed together on page 3, the sequence heading stayed with
its landscape table on page 12, and the short table stayed whole on
portrait page 23. The repeated headers, font choices, and duration
phrase breaks matched the earlier orientation trial. TeX reported 48
overfull boxes in the discarded first-pass probes and zero in the
second pass. The matched LaTeX control and optimized Typst remain the
equivalent-landscape references at 21 and 23 pages respectively, with
six landscape pages each.

The public example, the synthetic portrait, reordered landscape and
already-fitting cases, the original Markdown thesis summary, static LISS
methodology with displayed code, and the technology report preserved
their extracted text and page breaks. The static LISS export did not
execute analysis code.

A synthetic four-column table exposed the limit of the fit test. The
portrait box fit within a page, but a 22-character inline code token
overflowed its fixed-width column by 22.23 pt after rotation was
cancelled. The PDF had overlapping words in all three affected rows.
The existing landscape export had no overfull boxes and no overlap.
The outer tabular width reflects the fixed column widths and therefore
misses overflow inside individual cells.

Five interleaved end-to-end runs gave medians of 1.34 s for the
baseline, 1.44 s with .aux reuse, and 1.44 s when measuring again on
each pass. The in-export probe added about 0.10 s. Reusing the choice
eliminated the duplicate measurement but yielded no discernible timing
gain here. Optimized Typst took 1.52 s against 0.79 s without its
pagination optimizer, or 1.92× against the 2.1× limit.

The .aux handoff works within the normal run. Keep the orientation
change experimental until the fit check can reject the demonstrated
cell overflow. The next question is whether the probe can detect that
overflow with TeX's own line measurements while retaining native
longtable flow. The test can start with ordinary in-export measurement
on each pass given the timing result for .aux reuse.

## TeX selection among preprocessed column allocations

The profile-free exporter now offers two alternative allocations for simple
fixed-width tables. Both leave the existing compact columns in place and
share the remaining space using either text volume or its square root, two
distributions also used by the Typst template. TeX retains a clean baseline
that fits on one page. Otherwise it chooses the shortest measured candidate
that fits without cell overflow and renders it as a normal longtable. The
baseline remains the fallback when the writer's table structure is unsuitable
or none of the candidates pass. The JSON comparison control bypasses selection.

The fit check repacks the actual paragraph lines at their assigned widths
and retains XeTeX's original protrusion kerns. Testing only the outer
tabular dimensions missed overflow in a fixed-width column. With the new
check, TeX rejected the shorter candidates for the synthetic inline-code
case and chose the one that retained the identifier on a single line
without an overfull box. Probes that exceed a page are compared using
integer height units. The initial TeX dimension sum overflowed on a
160-row fixture, while the integer sum rendered it and its 320- and
640-row variants with every row present.

The synthetic portrait and reordered landscape fixtures each went from
two pages to one. The fitting table, public example, original Markdown
thesis summary, static LISS methodology with displayed code, technology
report and economics term paper preserved their extracted text and page
breaks. The existing warnings in the economics term paper were unchanged.
The LISS export did not execute analysis code.

On the lesson plan, the sequence table went from six landscape pages to
three. The profile-free output went from 26 pages with eleven landscape
pages to 23 pages with eight. Both duration phrases stayed together.
The matrix heading and scoring key remained on page 3, the sequence
heading stayed above its table on page 13, and the headers repeated.
The short table stayed whole on page 21 in landscape, so portrait
continuation remains the outstanding placement check. TeX produced no
overfull boxes and the PDF word boxes showed no substantial overlap or
extension past the page edges. The font set was unchanged. For equivalent
landscape choices, the matched LaTeX control and optimized Typst still
used 21 and 23 pages respectively, with six landscape pages each.

Five interleaved end-to-end runs gave medians of 1.31 s for the
profile-free baseline, 1.42 s for measured widths, and 1.31 s for the
matched LaTeX control. Both profile-free LaTeX versions used two normal
Tectonic passes. Optimized Typst took 1.45 s against 0.78 s without its
pagination optimizer, or 1.86× against the 2.1× limit.

Next question. Use the same cell-overflow check when comparing portrait
and landscape width candidates. Check whether the shorter sequence and
the intact portrait short table can coexist using general defaults,
including on tables whose wider page is necessary for an unbreakable
cell. Keep Typst as the production default and the recurring work paused.

## Side-by-side corpus rerun after measured widths

Reran the current profile-free LaTeX exporter and the installed Typst
defaults on ten inputs, including the public example, both thesis
representations, static LISS chapters and two other academic documents.
The original thesis summary and the converted full thesis are separate
inputs. The two static methodology variants count separately. The
Zulassungsarbeit remains pending. No Quarto code ran.

LaTeX exported all ten inputs. Typst exported eight and reproduced the
content-type error on the converted thesis and the unresolved-label
error on the exported term paper. For the eight common exports, six had
the same page count. The public example used three pages in LaTeX and
four in Typst, and the technology report used six and seven respectively.
Every successful corpus export in this set used portrait pages. Five
LaTeX exports still had overfull-box warnings, including the converted
thesis and term paper. These are export and page-count checks. Layout
parity still requires checking the individual pages.

The landscape evidence still comes from the lesson plan and synthetic
fixtures. The profile-free lesson plan and optimized Typst both used 23
pages, with eight landscape pages in LaTeX and six in Typst. The short
table's portrait continuation remains the outstanding placement check.

### Page counts and geometry of the corpus exports

| Input | LaTeX | Typst | Layout finding |
| --- | ---: | ---: | --- |
| Public example | 3 | 4 | LaTeX puts the contents before the shared cover. Its figure and table captions appear, but the frontmatter-requested lists are absent and the Typst-specific inline references are blank. Typst prints both lists and resolves the references. |
| Full thesis, converted | 22 | Failed | LaTeX has residual cell and prose width warnings. Word boxes enter the right margin by up to 15.3 pt. Typst stops with a content-type error. |
| Thesis summary, original Markdown | 2 | 2 | Both remain within the margin tolerance and break the pages at different points. |
| LISS introduction | 3 | 3 | Both remain within the margin tolerance and distribute the prose differently across the pages. |
| LISS methodology, inline version | 6 | 6 | A LaTeX inline-code line extends 57.4 pt into the right margin on page 4. Typst stays within the margin tolerance. |
| LISS methodology, displayed-code version | 6 | 6 | Both stay within the margin tolerance. Promoting the two code examples to display removes the LaTeX overflow. |
| LISS results | 11 | 11 | LaTeX has text in the right margin on five pages, with its farthest word box at the page edge. Typst stays within the margin tolerance. |
| LISS conclusion | 4 | 4 | One LaTeX word box extends 2.4 pt beyond the right edge on page 1. Typst stays within the margin tolerance. |
| Economics term paper | 10 | Failed | LaTeX still warns about bounded cells even though their text stays inside the page margins. Typst stops at an unresolved reference label. |
| Technology report | 6 | 7 | Both stay within the margin tolerance and show the contents on page 1. The LaTeX final page has sparse text. |

The geometry check used Poppler's extracted word boxes and a 4 pt
tolerance at the 25.4 mm margins. No two word boxes substantially
overlapped by the check's criterion of more than half the smaller
box and at least 2 pt in each direction. These observations cover text
geometry and the public example's cover, lists, and references. They
are not a full visual or typographic review.

### Visual review and local raster checks

Reviewed all pages of the public example and the original published thesis
summary in both backends. Reran the public example with the supplied
bibliography, which resolved the citations in both PDFs and kept the page
counts at three and four. The visual differences remained. LaTeX prints
the contents above the shared cover, uses a tighter ruled table, and omits
the requested figure and table lists. The raw Typst cross-references leave
blanks in the LaTeX sentence. Typst presents the intended cover order,
table heading style and quotation rule, and includes the lists. It leaves
the List of Tables heading at the bottom of page 3 and puts the entry on
page 4. In the thesis summary, LaTeX prints the frontmatter title, author,
and date without a cover flag. Typst starts directly with the body.

Measured the rendered pages locally for the private inputs and the lesson
plan. The LaTeX PDFs for LISS results and conclusion had dark pixels within
one 216-dpi pixel of the right page edge in the affected lines. The inline
methodology line visibly intrudes into the margin. The technology report
has a sparse last page in both layouts. The profile-free lesson plan also
has a short portrait page between two landscape sections near the end.
The same section of the optimized Typst export keeps the short table on
the portrait page and fills more of that page. The private checks used
raster geometry and word locations. Private pages stayed local.

The visual evidence favors retaining Typst as the default. The LaTeX
candidate now chooses useful widths and preserves some metadata that
Typst omits. It still needs the portrait continuation, the public
frontmatter features, and a native solution for visible prose and code
overflow before judging overall layout parity.

## Native LaTeX lists for existing frontmatter

The LaTeX exporter now uses the shared Seminar placement filter for
`list-of-tables`, `list-of-figures`, and `list-placement`. The placement
filter emits LaTeX's native list commands and keeps the existing rules
for front lists and for back lists before an appendix. An explicit
Pandoc `lot` or `lof` request continues to use Pandoc's native placement
for that list, so the two settings can coexist without a duplicate.

With the supplied bibliography, the public example still has three
LaTeX pages. Both lists now appear after the bibliography on page 3,
each with its numbered entry and a correct reference to page 2. The
rendered headings and their entries stay together. The public Typst
source generated from the feature checkout is byte-identical to the
source before the change. The nine other corpus PDFs and both LaTeX
lesson-plan controls kept identical extracted text and word positions.
The regression suite covers front placement, a disabled switch, back
placement before an appendix, and an explicit native list option.

The next frontmatter question is how to place the custom cover before
Pandoc's table of contents while preserving the native include-before
inputs. The lists leave table pagination and the previous 2.1× Typst
overhead check unchanged. The portrait continuation and prose overflow
findings remain open.

## Cover before Pandoc's contents

The LaTeX exporter now hands its cover to Pandoc's native frontmatter
through a thin Lua writer. The writer prepends the cover to
`include-before` and delegates the document and template to Pandoc's
LaTeX writer. It preserves the order of multiple `--include-before-body`
files and the native precedence of those files over YAML includes.
The stock template still handles the contents, title without a custom
cover, and page numbering. The explicit Pandoc `--to=latex` override
bypasses this writer and retains the old body placement.
[Pandoc custom writer API](https://pandoc.org/custom-writers.html)

The public example now puts the shared cover before the contents. Its
three pages and native table and figure lists are intact. The technology
report remains six pages and only its first page changed. The other
eight corpus PDFs and both LaTeX lesson-plan controls kept identical
word positions and page breaks. The public Typst source from the
feature checkout was byte-identical to the previous version. The
tests cover a shared cover with a YAML include, a dedicated cover with
two command-line includes, and a disabled cover. All 31 tests passed.

Four interleaved lesson-plan runs gave median LaTeX times of 1.435 s
before and 1.465 s after. Optimized Typst took 1.525 s against 0.795 s
with pagination optimization disabled, or 1.92× against the 2.1× limit.

Next frontmatter question. Check whether a constrained conversion of
existing figure and table references can preserve the original Markdown
without accepting arbitrary backend-specific markup. The portrait
continuation and prose overflow findings remain open.

## Native LaTeX cross-references for existing figure and table markers

The LaTeX export recognizes an exact `@label` inside the documented
Typst raw-inline syntax when the label identifies a unique captioned
figure or table. It emits a native LaTeX cross-reference, which takes
its type name, number, and hyperlink destination from the target.
Other raw Typst markup follows Pandoc's existing LaTeX behavior.
The filter runs before the table layout alternatives are generated.

With the supplied bibliography, the public example renders the two
references as Figure 1 and Table 1, with PDF links to their respective
captions. It remains three pages and retains the cover order and both
lists. Forward references to Figure 2 and Table 2, references in the
contents, and ignored unsupported references have regression coverage.
All 33 tests passed. The public Typst source from the feature checkout
was byte-identical to the previous version. The other nine corpus
exports and both LaTeX lesson-plan layouts retained identical extracted
text and word positions. Pagination was unchanged, so the previous
Typst comparison of 1.92× against the 2.1× limit still applies.

Next layout question. Can the measured cell-overflow check safely reject
portrait candidates that overflow while allowing the short lesson-plan
table to stay whole in portrait? Verify the same behavior on a synthetic
table that needs landscape and one with a clean portrait fit.

## Static Quarto fence preparation for the width audit

The static Results and Conclusion fixtures contain bare Quarto language
fences such as `{r}`. Pandoc's Markdown reader treated parts of them as
prose or inline code. The same edge-reaching text reproduced with native
Pandoc/Tectonic at A4, 25.4 mm margins and 11 pt Libertinus Serif. This is
a source-preparation issue for static Quarto input.

For corpus work, `prepare-static-quarto.py` changes the language attribute
of closed, separated, top-level `{language}` fences to Pandoc's
`{.language}` syntax. It reads from stdin and writes a derived copy to
stdout. It preserves the code, including chunk directives, and skips
fences with additional attributes and unclosed fences. A Mermaid block
becomes a static code block. No code ran and no datasets were fetched.
For example, from the checkout:

```sh
uv run --no-project python experiments/latex/prepare-static-quarto.py \
  < "$original_qmd" > "$scratch/derived.md"
```

All 19 Results chunks and the Conclusion chunk matched the original
chunk bodies in the prepared Pandoc AST. Results recovered two tables
and now uses 14 LaTeX pages with one landscape page, compared with 11
portrait pages before preparation. Its rightmost word box moved from
1.8 pt beyond the physical page edge to 36.5 pt inside the right margin
region. All remaining width warnings are associated with inline code.
The prepared Results input uses 12 portrait pages in optimized Typst.
Conclusion stays four portrait pages in both backends. Its LaTeX
overfull warning cleared, and its rightmost word box stays within 2 pt
of the intended margin. Native Pandoc/Tectonic still extends displayed
code to the page edge on the prepared inputs. Seminar's existing
displayed-code wrapping handles that distinct failure.

The matched-geometry warning audit also reproduced the methodology's
57.60 pt inline-code warning and the economics term paper's bounded cell
warnings in native LaTeX. The displayed-code methodology control stayed
clean in both exporters. The converted thesis still has prose and cell
warnings, including a sub-point table warning, after the large native
table alignment failures are handled. A math-adjacent Results warning
cleared with the fence preparation. The audited cases yielded no
confirmed URL overflow.

Four interleaved runs gave median Results export times of 1.193 s for
the original static input and 1.542 s for the prepared input, which
includes the additional code blocks and tables. In the same session,
optimized Typst took a median 1.510 s on the original lesson plan,
against 0.793 s with optimization disabled. Its pagination overhead
was 1.90× against the 2.1× limit.

The public example stayed at three pages. The original lesson plan
retained the reviewed geometry in both LaTeX modes and optimized Typst:
23 pages and eight landscape pages profile-free, 21 and six for the
matched LaTeX control, and 23 and six for optimized Typst. The matched
layout retains all three placement checks and repeated headers without
substantial word-box overlap. Profile-free LaTeX still places the whole
short table in landscape. The font and paragraph settings are unchanged.
All 35 tests passed.

Keep Typst as the production default. Audit the remaining real inline
code cases against native line-breaking options on the normalized inputs,
and compare the genuinely bounded table failures separately. The source
preparation leaves exporter defaults and the original corpus inputs
intact.

## Optional argument breaks in inline code

Native Pandoc/Tectonic at matched geometry reproduced the 57.60 pt
Methodology warning and three warnings in the prepared Results chapter.
They occur in prose paragraphs containing inline function calls. A
space-only control did not fix the Methodology case. Permitting ordinary
TeX breaks after opening parentheses and commas cleared it and two
Results warnings. Splitting at underscores also cleared the last
Results warning in a scratch control. The default keeps identifiers
intact. The [fvextra inline break options](https://ctan.org/pkg/fvextra)
support a similar punctuation strategy for verbatim commands.

The LaTeX exporter now gives TeX optional breaks at those two
delimiters in ordinary inline code. Each piece still goes through
Pandoc's LaTeX writer, preserving the literal characters and their
formatting. Headings, captions, table cells, linked code, footnotes,
and attributed code use the existing path. The synthetic control
reproduces visible overflow with a long call and verifies that the
new path keeps every argument. It also checks that a short identifier
and code in headings, cells, and links keep their native markup.

Methodology remained six portrait pages and cleared its margin
overflow. Prepared Results remained 14 pages with one landscape
page. Text in the right margin dropped from three pages to one, with
a 26.13 pt warning remaining. The same optional breaks removed the
same diagnostics in the native control. The untreated Quarto inputs
still require fence preparation. The public example and six other
corpus inputs kept identical text positions and page breaks.

Four interleaved runs on the same prepared Results input gave median
LaTeX export times of 1.670 s for the control and 1.571 s with optional
breaks. Typst's lesson-plan medians were 1.550 s optimized and 0.893 s
with pagination optimization disabled, or 1.74× against the 2.1× limit.
No rerun or caching settings changed.

The original lesson plan matched the previously reviewed text and word
positions in both LaTeX modes and optimized Typst. Profile-free LaTeX
used 23 pages and eight landscape pages. The matched control used 21
pages and optimized Typst used 23, both with six landscape pages and all
three placements, repeated headers, and no substantial word-box overlap.
The short table still rotates in profile-free LaTeX. All 37 tests passed.

Keep Typst as the production default. Next question. Can the remaining
long inline identifier be presented as displayed code in the static
fixture while preserving its surrounding prose? Check the separate
bounded-cell cases with native widths before making a broader change
to column allocation.

## Displaying the remaining Results expression

Traced the remaining 26.13 pt warning to a multi-call code expression
in an ordered list item. A local Markdown variant puts just that
expression in an indented fenced block within the same item. The
frontmatter, list numbering, ordered prose and code tokens, and 78
other top-level blocks match the prepared control. The blank lines
required by the fence make the list loose, adding ordinary paragraph
spacing within it. This change is source preparation for the fixture.
The exporter and the original corpus inputs are untouched.

| Prepared Results input | Seminar | Native Pandoc/Tectonic | Optimized Typst |
| --- | --- | --- | --- |
| Inline expression | 14 pages, one landscape, 26.13 pt warning | 12 portrait pages, 26.13 pt warning for the expression | 12 portrait pages, full expression present |
| Displayed expression | 14 pages, one landscape, no overfull boxes | 12 portrait pages, 126.29 pt displayed-code warning and the expression clipped | 12 portrait pages, full expression present |

The native controls used A4, 25.4 mm margins and 11 pt Libertinus
Serif. Adding the same standard `fvextra` display-wrap settings
already used by Seminar removed the new native displayed-code warning.
The Seminar PDF contains the entire expression on page 6 in both
layouts. Its furthest word box in the right margin moved from 27.2 pt
past the text margin to within 2 pt. The test for wrapping displayed
code now checks that a fenced block inside a numbered item retains
its final marker, the item's continuation, and the next item.

The repaired thesis, Methodology, displayed-code Methodology control,
and economics paper gave the same width diagnostics as the preceding
audit. The economics native and Seminar cell warnings remain identical.
They concern bounded cells and did not benefit from changing code
presentation. The audit gives no new basis for automatic column
redistribution.

Four interleaved runs gave the same 1.449 s median for the inline and
displayed Results variants. On the original lesson plan optimized
Typst took 1.395 s against 0.731 s with its optimizer disabled, or
1.91× against the 2.1× limit. The public example and the lesson plan
matched the previously reviewed text positions. The matched LaTeX
control used 21 pages and optimized Typst used 23, with six landscape
pages each, all three placements, repeated headers and the same
typography as their respective controls. The profile-free LaTeX
version still uses 23 pages and eight landscape pages, with the short
table in landscape. All 37 tests passed.

Keep Typst as the production default. Next question. Identify the
remaining thesis prose overflow in a minimal native case and check
whether its source markup is responsible before changing typography.
Keep the explicit-width table warnings in a separate comparison.

## Restoring one escaped display equation in the converted thesis

The remaining 9.36 pt prose warning was a conversion artifact. The
content was explicitly marked as display math but its escaped TeX was
typeset as text. It protruded about 10 pt into the right margin on page
8 in both Seminar and native Pandoc/Tectonic. A local Markdown variant
replaces that one literal display with Pandoc's native display-math
delimiters, preserving its TeX payload and the surrounding AST. Both
exports stay at 22 pages and lose that warning. A synthetic equation
reproduced the literal-text overflow and fit as native display math.

Recovering all tagged displays at once and globally enabling Pandoc's
backslash-math reader extensions both caused compilation failures in
the converted thesis. The tested one-equation correction belongs in
the derived input. The original source, corpus manifest, and exporter
defaults were preserved. Typst still reports a content-type error on
the converted thesis with either input.
[Pandoc math reader extensions](https://pandoc.org/MANUAL.html#extension-tex_math_double_backslash)

The separate 14.14 pt thesis table-cell warning and the 0.77 pt table
alignment warning remain. The economics cell warnings reproduced with
the same widths in native Pandoc/Tectonic. Methodology still compiles
cleanly under Seminar, while native LaTeX reproduces its inline-code
warning. The Methodology display variant stays clean in both logs.
The technology report is another clean Seminar control. These cases
give no new evidence for automatic column redistribution.

Four interleaved thesis exports gave medians of 1.514 s for the
literal version and 1.519 s with native display math. The public
example and original lesson plan matched the previously reviewed
word positions. The matched LaTeX export retained 21 pages and
optimized Typst retained 23, both with six landscape pages and all
three placements, repeated headers, and no substantial word-box
overlap. Profile-free LaTeX remains at 23 pages and eight landscape
pages with the short table in landscape. The Typst medians were
1.472 s optimized and 0.766 s unoptimized, or 1.92× against the
2.1× limit. All 38 tests passed.

Retain Typst as the production default. The profile-free LaTeX
placement gap remains visible, and the converted inputs still need
backend-specific preparation. The recurring experiment was paused.
If the work resumes, the next question is whether measured portrait
fit can keep a short table in portrait while rejecting the known
cell-overflow case.

## Overflow-checked portrait placement for short tables

When the existing rule would rotate a simple short table, the
profile-free exporter now measures its portrait layout before placing
the lead-in. It reuses TeX's cell-overflow check and the existing
short-table height limit. A clean fit stays portrait and TeX reserves
the measured space before the native longtable. The outer width check
honors TeX's normal rounding tolerance. The individual line checks
still reject cell overflow.

The synthetic narrow-cell fixture keeps a clean table and its lead-in
on one portrait page. A version with a wider identifier stays in
landscape and has no overfull boxes. Forcing that version to portrait
reproduces the overflow. The fixture also exercises a fractional
column preamble whose native rounding adds about 0.006 pt to the
outer width.

The original lesson plan went from 23 pages and eight landscape pages
to 22 pages and seven landscape pages. The matrix heading and scoring
key remain on page 3. The sequence heading stays with its table on
page 13, the headers repeat, and both duration phrases stay together.
The short table is whole on portrait page 21. TeX reported no overfull
boxes and the PDF check found no substantial word-box overlap or
out-of-page text. The matched LaTeX control and optimized Typst still
use 21 and 23 pages respectively with six landscape pages each. The
profile-free export still rotates one additional table.

Four interleaved runs gave medians of 1.467 s for the LaTeX control
and 1.475 s with the portrait probe. Optimized Typst took 1.490 s
against 0.778 s without optimization, or 1.92× against the 2.1×
limit. The public example, repaired thesis, static Methodology,
Results variants, economics paper and technology report kept their
prior word positions. All 40 tests passed.

LaTeX is the migration target. Continue verifying its profile-free
defaults on varied academic inputs, using native TeX behavior and
source preparation where appropriate. A migration recommendation
should cover ordinary text, figures, references and lists as well as
wide tables. Production continues to use Typst while this work proceeds.
The next layout question is whether the remaining extra break for a
landscape section stems from orientation or surrounding flow, and
whether a representative second case reproduces the problem.

## Blank-page fit versus the surrounding flow

Two short tables on the lesson plan fit a blank portrait page at
their existing widths. Their measured heights, including longtable
spacing, were about 531 and 436 pt. Both exceed the existing 420 pt
short-table limit. The current landscape choice keeps each table and
its lead-in together.

A scratch control accepted any clean blank-page portrait fit and
let tables above the short-table limit flow normally. It used 21
pages and five landscape pages, compared with 22 and seven for the
current exporter. Both newly portrait tables split across two pages.
Reserving their full measured space kept both tables whole and
returned the total to 22 pages, with five in landscape. The matrix
and sequence retained their headings and repeated headers.

The same trade-off reproduced on a five-row synthetic table. It
fit on one portrait page with following prose when the page started
empty. With preceding material, the trial split its rows across
two portrait pages. The current exporter kept the rows and lead-in
together on a landscape page in a three-page export. The regression
checks that the rows and lead-in share a page, allowing a future
improvement in page count or orientation.

Four interleaved runs gave medians of 1.435 s for the current
exporter and 1.410 s for the blank-page-fit trial. Optimized Typst
took 1.435 s against 0.770 s without optimization, or 1.86×
against the 2.1× limit. Keep the current policy. The next comparison
should broaden the academic corpus with independent, genuinely
wide tables and assess whether any remaining rotation or overflow
failure repeats beyond the lesson plan.

## Measured fallback for top-level natural-width tables

The same natural-width alignment failure reproduced with a simple
captioned table at the document root. At A4, 25.4 mm margins and 11 pt
Libertinus Serif, stock Pandoc/Tectonic reported 114.49 pt of alignment
overflow and the prior Seminar exporter reported 167.22 pt. Both PDFs
clipped the rightmost data cell. The profile-free exporter now applies
the existing TeX width probe to eligible top-level tables that still
have natural-width columns after the usual table preparation. TeX keeps
its native layout when the table fits.

Both top-level and nested fixtures retain one caption, a resolved
reference and the final data cell with no overfull boxes. The fitting
control retained identical word positions. A reordered 81-row version
repeated its complete header on both pages and retained all row labels.
The converted thesis, the original Markdown thesis summary, static LISS
Methodology and Results, the economics paper, the technology report,
and the public example retained their page counts, word positions and
width diagnostics. The converted thesis's five natural-width tables
also kept the same diagnostics when tested as standalone top-level
tables. Its remaining bounded-cell warnings give no new evidence for
automatic redistribution. The 41 tests include figures, references,
headings, lists, and portrait and landscape table cases.

Fresh lesson-plan exports matched the previously reviewed word boxes.
The matrix heading and scoring key, sequence heading and intact short
table are on pages 3, 13 and 21 in profile-free LaTeX, with repeated
headers and no substantial word-box overlap or out-of-page text. The
matched LaTeX control and optimized Typst again use six landscape pages
each, compared with seven profile-free. Total pages were 21, 23 and 22,
respectively. Both backends use A4. LaTeX rotates the portrait page box
for landscape pages, while Typst uses a landscape page box.

Four interleaved runs gave medians of 1.441 s for the candidate and
1.445 s for the prior exporter. Optimized Typst took 1.406 s against
0.754 s without pagination optimization, or 1.86× against the 2.1×
limit.

A short hyperlink in one cell of the wide synthetic table caused the
safety check to skip measurement and reproduced clipping. The next
question is whether a representative academic input also hits this
case and whether TeX can measure the link's printed width without
emitting duplicate annotations or changing the table's actual links.

## Hyperlinks in natural-width tables

The public example and sampled academic sources contained seven
natural-width tables, none with hyperlinks in their cells. The linked
synthetic table still reproduced a clipped final cell at equivalent
geometry in stock Pandoc/Tectonic and the prior exporter. Their
alignment overflows were 114.49 pt and 167.22 pt, respectively.

The natural-width probe now permits links with no identifier and uses
hyperref's `NoHyper` environment inside the measurement box. Pandoc
still typesets the link text and bare URL for measurement. The final
table retains its ordinary active links. The probe still excludes
anchors, notes and unsupported cell content, and the other table
probes keep their existing eligibility. The regression checks a named
link and a bare URL in both an overflowing and a fitting table. The
wide table wraps with no overfull boxes and keeps the final cell.
The fitting table keeps its native layout. Each PDF contains one
annotation per target. [Hyperref manual](https://tug.ctan.org/macros/latex/contrib/hyperref/doc/hyperref-doc.html)

The public example and six rerendered academic inputs kept the same
page counts, word boxes and width diagnostics. All 42 tests passed.
The three lesson-plan placements and repeated headers matched the
prior exports. Raster comparisons of the three placement pages were
pixel-identical between the two LaTeX candidates. No substantial
word-box overlap or out-of-page text appeared. Profile-free LaTeX
still uses 22 pages and seven landscape pages. The matched LaTeX
control and optimized Typst use 21 and 23 pages respectively, each
with six landscape pages. LaTeX rotates the A4 page box and Typst
uses a landscape A4 page box.

Four interleaved runs gave medians of 1.430 s for the candidate and
1.423 s for the prior exporter. Optimized Typst took 1.394 s against
0.746 s without optimization, or 1.87× against the 2.1× limit.

The public example and converted thesis each provide one figure.
The next question is whether documents with several nearby figures
and references retain clear placement and correct list entries under
native LaTeX float behavior. Add a multi-figure fixture and a
representative academic source with its local assets before deciding
whether any figure placement behavior needs to change.

## Finish pending figures before the back list

Four nearby figures with short surrounding prose exposed a float
ordering problem. At A4, 25.4 mm margins and 11 pt Libertinus Serif,
stock Pandoc/Tectonic and the prior exporter both placed the fourth
figure after the List of Figures and, when included, the appendix.
References and list page numbers resolved correctly. The issue came
from deferred floats, with no width overflow in the fixture.

The prototype uses the standard `placeins` float barrier at the start
of a Seminar back-list block when the List of Figures is requested.
LaTeX still chooses float placement throughout the body. The barrier
keeps the fourth figure before the list and appendix in two pages.
A plain `\clearpage` at the same boundary used three. Optimized Typst
kept the same order across three A4 portrait pages. The PDF regression
exercises a forward reference, all four figure numbers, and each
list entry's actual page number. [Placeins package documentation](https://tug.ctan.org/macros/latex/contrib/placeins/placeins-doc.pdf)

The compact three-figure fixture and the five-figure front-list
control retained their page counts and ordering. The barrier also
moved a back list onto a third page in a five-figure fixture whose
prior two-page ordering was already correct. The package's `below`
option showed the same cost in the native control. The public example
and six academic corpus inputs retained identical word boxes and
width diagnostics, including a separate converted-thesis trial with
its local figure and a back list. The original Markdown thesis
summary was tested separately. The figure-heavy cases are synthetic.
All 43 tests passed.

Fresh lesson-plan exports again retained the three placement checks,
repeated headers and typography, with no substantial word-box
overlap or out-of-page text. The three checked LaTeX pages were
pixel-identical to the prior exporter. Profile-free LaTeX used 22
pages and seven landscape pages. The matched LaTeX control and
optimized Typst used 21 and 23 pages respectively, each with six
landscape pages. LaTeX rotates the A4 page box and Typst uses a
landscape A4 page box.

Four interleaved runs gave a 1.953 s median for both exporters on the
queued-figure fixture. On the lesson plan the candidate took 1.455 s
and the LaTeX control 1.469 s. Optimized Typst took 1.441 s against
0.752 s without optimization, or 1.92× against the 2.1× limit.

Next, look for a representative local academic source with several
figures and their assets. Check whether the extra list page appears
there and whether figures near an automatic landscape table keep
their section, caption and reference.

## Figures around an automatic landscape table

A synthetic document queues four figures before a wide table and
places a fifth after it. Seminar produced four A4 pages in portrait,
portrait, landscape, portrait order. The fourth figure remained in
the preceding section. The landscape table shared its page with the
heading and lead-in. The fifth figure, back list and appendix occupied
the following portrait page. The figure and table references resolved
and the list entries pointed to the correct pages. A stock
Pandoc/Tectonic control at the same margins and font size, with a
matching explicit landscape boundary, produced the same order and
page count. Neither export reported an overfull box. The run adds a
regression test for these boundaries and keeps the existing float and
orientation rules.

The local manifest, neighboring academic Markdown and Quarto sources,
and the synchronized Documents folder yielded no independent Markdown
input with several captioned figures and all assets present. The
converted thesis supplied one locally available figure for the
academic control. The prior five-figure example with an extra list
page therefore remains a synthetic limitation. The public example,
the converted thesis and original Markdown thesis summary, static
LISS inputs, and two other academic cases kept their page counts,
word boxes and width diagnostics. No Quarto code ran. All 44 tests
passed.

The three lesson-plan placements and repeated headers matched the
previous exports, with no substantial word-box overlap or out-of-page
text. The checked LaTeX pages were pixel-identical. Profile-free
LaTeX still used 22 pages and seven landscape pages. The matched
LaTeX control and optimized Typst used 21 and 23 pages respectively,
with six landscape pages each. LaTeX rotates the A4 page box and
Typst uses a landscape A4 page box. Four interleaved runs gave a
1.439 s LaTeX median and Typst medians of 1.420 s optimized and
0.759 s without optimization, or 1.87× against the 2.1× limit.

Next, check footnotes and their targets across continued tables and
orientation changes, using the converted thesis as a prose-note
control. Verify how native longtable handles a note on a later
page before touching the probes that currently exclude notes.

## Keep table typography out of footnote bodies

The continued-table audit used a portrait table with one body note
on its second page and two landscape variants with a header or
caption note plus a later body note. Native Pandoc 3.13 and Tectonic
ran at A4, 25.4 mm margins and 11 pt Libertinus Serif, with the same
landscape boundary for the rotated variants. The single table note
and surrounding prose notes had sequential numbers and valid PDF
targets. In both multi-note variants, all printed note numbers and
bodies were present, but the first table-note link had no PDF
destination. Stock Pandoc/Tectonic reproduced that link failure.
There were no overfull boxes in these fixtures.

The previous exporter also applied table-header bolding and
cell-only line-breaking adjustments inside the notes. The table
styling walk now skips note bodies. The header marker keeps its
header formatting, while the note body uses native footnote
typography and retains explicit source emphasis. The rendered
landscape example confirmed regular weight for the header note,
with the same numbering and pages. The regression checks the
generated TeX for both header and body notes. It keeps existing
measurement eligibility and Pandoc's handling of footnote targets.

The converted thesis and the original Markdown thesis summary
were checked separately. Both prose-note links in the converted
thesis resolved. The public example, both thesis versions, the
static LISS cases and two other academic documents kept their page
counts, word boxes and width diagnostics. All 45 tests passed.

The three lesson-plan placements and repeated headers matched the
previous exports. The checked pages were raster-identical, with no
substantial word-box overlap or out-of-page text. Profile-free LaTeX
used 22 pages and seven landscape pages. The matched LaTeX control
and optimized Typst used 21 and 23 pages respectively, each with
six landscape pages. LaTeX rotates the A4 page box and Typst uses a
landscape A4 page box. Four interleaved runs gave medians of 1.407 s
for the candidate and 1.418 s for the prior exporter. Optimized
Typst took 1.401 s against 0.742 s without optimization, or 1.89×
against the 2.1× limit.

The next question is whether a supported Pandoc or LaTeX mechanism
can give every split footnote mark its own destination in a continued
table, while retaining the printed numbers and note placement.

## Use Pandoc's upstream deferred-footnote fix

Pandoc 3.14 assigns a distinct identifier to each deferred footnote
and uses its default LaTeX template to pair the mark and text. Seminar
already uses that template. The official macOS binary was verified
against the published SHA-256 and run from a temporary directory.
The installed Pandoc 3.13, production Typst and normal Tectonic
reruns were preserved. [Upstream fix](https://github.com/jgm/pandoc/issues/11936)

Each five-note landscape fixture now has five valid PDF link targets
in Seminar and in the native 3.14 control at equivalent geometry.
Numbering, note pages and page orientation match the 3.13 outputs.
The four-note portrait fixture also retains all four targets. None
of these fixtures reported an overfull box. The regression accepts
both writer syntaxes and checks that the 3.14 PDF has a destination
for each of the two table notes. With 3.13 the note bodies still print,
and the first link can be unresolved when a table has multiple notes.

The public example, both thesis versions, the static LISS cases and
two other academic inputs had the same page counts, word boxes and
width diagnostics across Pandoc versions. The three lesson-plan
placements and repeat headers matched the prior reviews. The checked
pages were raster-identical, with no substantial word-box overlap or
out-of-page text. Profile-free LaTeX used 22 pages and seven landscape
pages. The matched LaTeX control and optimized Typst used 21 and 23
pages respectively, each with six landscape pages. LaTeX rotates the
A4 page box and Typst uses a landscape A4 page box.
All 27 LaTeX tests passed with each Pandoc version. The 18 shared
tests passed with the installed version.

Four interleaved runs gave LaTeX medians of 1.426 s with Pandoc 3.14
and 1.413 s with 3.13. Installed Typst took 1.377 s optimized and
0.740 s with optimization disabled, or 1.86× against the 2.1× limit.

Next, check whether a short portrait table with a caption splits
near the page boundary when an equivalent uncaptioned table stays
whole. Compare the native layout first. A captioned table currently
skips the TeX reservation probe because the caption can carry
numbering, anchors and notes.

## Keep short captioned portrait tables whole

Near a page boundary, stock Pandoc/Tectonic and the prior exporter
split a six-row captioned table between pages 1 and 2 at A4, 25.4 mm
margins and 11 pt Libertinus Serif. With more room on page 1, the
uncaptioned control fit there while the captioned table still split.
A caption spanning three lines reproduced the split. None of these
fixtures had width overflow.

The short-table reservation now also covers simple captioned portrait
tables. A one-table hook reads the actual first header box, including
the caption, along with the body chunk and final footer before
`longtable` starts placing rows. It uses the existing height limit
and lets LaTeX place the same boxes, so the caption and its label
are typeset only once. The hook relies on the internal
`longtable` start and boxes. It applies when the full body fits in
one chunk and the first header box is available. Captions or cells
with notes and other unsupported content keep native flow.
[Longtable package source](https://github.com/latex3/latex2e/blob/main/required/tools/longtable.dtx)

The six rows and caption now share page 2 in a two-page export.
The PDF destination, cross-reference and List of Tables entry point
to that page. The three-line caption also stays with its rows.
The roomy fixture stays on one page. A six-row table with tall
rows continues across three table pages as before, and the caption
footnote control keeps its prior layout. The regression exercises
the page-boundary case and passed with Pandoc 3.13 and 3.14.
All 28 LaTeX tests and 18 shared tests passed.

The public example, both thesis versions, the static LISS cases and
two other academic inputs retained their page counts, word boxes
and width diagnostics. The profile-free lesson plan retained all
three placements and repeated headers at 22 pages and seven
landscape pages. The checked placement pages were raster-identical
to the control, with no substantial word-box overlap or out-of-page
text. At matched orientation, LaTeX used 21 pages and optimized
Typst used 23, with six landscape pages each. LaTeX rotates the A4
page box and Typst uses a landscape A4 page box.

Four interleaved runs with Pandoc 3.14 gave medians of 0.959 s for
the candidate and 0.973 s for the control on the captioned fixture.
On the lesson plan they took 1.428 s and 1.437 s, respectively.
Installed Typst took 1.356 s optimized and 0.760 s without
optimization, or 1.79× against the 2.1× limit.

A nearby heading and lead-in can still stay on the previous page
when the reserved table moves. Next, check whether a supported
native mechanism can keep a short portrait table with its immediate
lead-in without moving unrelated prose.

## Test portrait-table lead-ins at the page boundary

Stock Pandoc 3.14 and Tectonic reproduced the separated heading and
short captioned table at the same A4 geometry and font size. The
`samepage` environment and a `\nopagebreak` before the table did
not change the break. Wrapping the heading and longtable together
in a minipage added a page and produced a roughly 31.5 pt vertical
overflow during output. There was no cell overflow in the regular
fixture. [TeX FAQ on page breaks](https://texfaq.org/FAQ-nopagebrk)

A fixed 12-baseline `\Needspace` before the heading kept the group
together in the six-row fixture. It also moved a one-row group
that already fit on page 1. A scratch trial boxed just the heading
and lead-in and measured them together with the actual table. It
kept the boundary group together, moved the table's first row by
5.3 pt in a roomy control, and changed chapter pagination in the
book-class fixture. These trials stay outside the exporter. The new
regression protects the fitting case, including the numbered
heading, lead-in, caption, row, cross-reference and list page number.
It passed with both Pandoc 3.13 and 3.14.

The manifest inputs had no top-level captioned table of six rows or
fewer immediately after a heading or its short lead-in. The public
example has a short captioned table elsewhere. This leaves the
heading/table split as a synthetic limitation in the tested corpus.
The public example, both thesis versions, the static LISS cases and
two other academic inputs retained their page counts, word boxes and
width diagnostics. All 47 tests passed.

Fresh lesson-plan exports kept the three placements and repeat
headers. The checked LaTeX pages were raster-identical to the prior
revision, with no substantial word-box overlap or out-of-page text.
Profile-free LaTeX used 22 pages and seven landscape pages. At matched
orientation, LaTeX used 21 pages and optimized Typst used 23, with
six landscape pages each. LaTeX rotates the A4 page box and Typst
uses a landscape A4 page box. Four interleaved runs gave a 1.459 s
LaTeX median and Typst medians of 1.429 s optimized and 0.759 s
without optimization, or 1.88× against the 2.1× limit.

Next, review the profile-free Pandoc 3.14 candidate across the
representative corpus for migration readiness. Identify which
remaining overflows, placement differences or compatibility issues
are materially visible in the academic exports, and distinguish
them from limitations seen only in synthetic fixtures.

## Migration readiness with Pandoc 3.14

The profile-free candidate exported all ten representative inputs.
Optimized Typst exported eight, with the converted full thesis and
the economics paper still affected by their content-type and
unresolved-reference errors. The published Markdown thesis summary
is a separate input and exported cleanly in both. The static LISS
checks ran Pandoc only. Julia's Zulassungsarbeit remains pending.

| Input | LaTeX pages | Typst pages | Main finding |
| --- | ---: | ---: | --- |
| Public example | 3 | 4 | Cover, contents, captions, references, and both lists present |
| Thesis summary | 2 | 2 | Both layouts stayed within the page margins |
| Full thesis, converted | 22 | Failed | The derived input needs native math restored |
| LISS introduction | 3 | 3 | Clean in both |
| LISS methodology, both variants | 6 each | 6 each | Clean in both |
| LISS Results, static | 14 | 12 | Displaying the long expression clears the LaTeX margin intrusion |
| LISS conclusion, static | 4 | 4 | Clean in both |
| Economics paper | 10 | Failed | LaTeX's fixed-cell diagnostics match native TeX |
| Technology report | 6 | 7 | Both layouts stayed within the page margins |

The remaining 14.14 pt and 0.77 pt warnings in the repaired thesis
came from escaped inline math in table headings. A local derivative
restores four explicitly marked inline expressions to native Math
nodes, retaining their TeX payload and surrounding structure. Both
Seminar and stock Pandoc/Tectonic then used 22 pages, with no width
warnings, off-page word boxes or substantial overlap. The smallest
right-edge clearance in Seminar improved from 56.7 pt to 70.1 pt.
The new synthetic fixed-width regression reproduces the literal
heading overflow and verifies that native inline math fits. The
correction belongs in the derived source. All 48 tests passed.

The static Results document still protrudes about 27 pt into its
right margin if the long expression is kept inline. Extra inline
break opportunities at spaces and closing delimiters had no effect.
The verified displayed-code derivative retains all content and
clears the warning in Seminar. The economics paper's explicit-width
cells still give 5.64, 6.25 and 13.97 pt diagnostics, reproduced
at the same geometry by stock Pandoc/Tectonic. Its page margins
and word boxes show no clipping or substantial overlap. The review
provides no basis for broad automatic redistribution.

The original lesson plan kept all three placements and repeated
headers. Its checked LaTeX pages were raster-identical to the prior
revision, with no substantial overlap or out-of-page text. The
profile-free candidate used 22 pages and seven landscape pages.
At matched orientation, LaTeX used 21 pages and Typst used 23, with
six landscape pages each. LaTeX rotates the A4 page box and Typst
uses a landscape A4 page box. Four interleaved runs gave a 1.430 s
LaTeX median and Typst medians of 1.382 s optimized and 0.753 s
without optimization, or 1.84× against the 2.1× limit.

Recommend adopting profile-free LaTeX as the production default
with Pandoc 3.14 or newer, subject to Adrian's approval. The
remaining limits are the extra automatic landscape page, native
warnings for some explicit narrow cells, source preparation for
converted math and unusually long inline expressions, and the
synthetic cases that stranded a portrait-table lead-in or used an
extra List of Figures page. A figure-heavy independent academic
source remains unavailable. The open decision is whether to
authorize the separate production change.
