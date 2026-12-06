# EL — the Economics Letters submission

**Economic cyclicality of AI models: Evidence from credit ratings**

**Fully self-contained.** Everything the paper needs — manuscript, analysis, artifacts,
tables, figures, gates and build — lives under `EL/`. It reads the repository's frozen
captures and `claims_revision.json` **read-only** and writes nothing outside this folder.

**Status: ready to submit**, pending the open items at the end. `EL/submission/` holds
exactly the files to upload; `UPLOAD_THESE.md` there lists each one and why.

```bash
bash EL/tools/build.sh                 # rebuild everything, then run all four gates
python EL/tools/make_submission.py     # assemble EL/submission/ from the gated build
```

| | |
|---|---|
| main text | **1,731** / 2,000 — 269 under |
| abstract | **100** / 100 |
| keywords · JEL | 6 · 4 (E32, O33, G24, G28) |
| highlights | 5 bullets, longest 73 / 85 chars |
| overfull boxes | **0** |
| numeric literals bound to an artifact | **85 / 85**, 0 unclaimed |
| table cells re-derived from the artifacts | **169 / 169**, 0 blank |
| manuscript | 12 pages, no unresolved references, no Type 3 fonts |

## What this paper argues

Holding firm fundamentals fixed and varying only the described macroeconomy establishes
*attribution*, not *excess*: an unchanged balance sheet is genuinely riskier in a recession.
The paper therefore benchmarks the observed response against both rating disciplines, and
the seven models satisfy neither. They move the rating enough to violate through-the-cycle
discipline, and only 11 to 41% of what a structurally calibrated point-in-time rater would,
every deviation interval excluding zero. Rank discrimination stays near 0.97, so the failure
is one of cyclical calibration rather than firm differentiation.

That framing, the mechanism evidence that carries it without relying on the models' stated
default probabilities, and the two-mandate capital section all exist to answer an earlier
round of review; `notes/REVISION_PLAN.md` maps each objection to what was done. The
correspondence itself is confidential and is kept outside this repository.

## What EL requires, and where each requirement is met

Source: the *Economics Letters* Guide for Authors, plus six published EL letters used as
formatting exemplars.

| EL rule | Here |
|---|---|
| **2,000 words**, excluding references | 1,731 main text — gated |
| Abstract **≤ 100 words** | 100 — gated |
| **1–7 keywords**, avoid joining with "and"/"of" | 6, none joined — gated |
| **Up to 6 JEL codes** | E32, O33, G24, G28 — gated for count and format |
| Highlights: **3–5 bullets, ≤ 85 characters**, separate **editable** file | `src/highlights.tex` → `out/highlights.docx`; longest 73 — gated |
| Numbered sections; abstract outside the numbering | `elsarticle` default |
| Author-date citations; alphabetical reference list | `elsarticle-harv.bst` |
| Title page as a separate file | `src/title_page.tex` → `out/title_page.pdf` |
| Generative-AI declaration in its own section before the references | present |
| Figures as separate files, logically named | `src/figures/Figure_1.pdf`, `Figure_2.pdf` |
| Editable source, `.tex` not PDF ("a PDF is not an acceptable source file") | `submission/source/` |
| Appendix floats numbered separately (Table A.1, Fig. A.1) | Table A.1–A.4 |
| Research data deposited, cited and linked (Option C) | Zenodo DOI in text and reference list |
| No vertical rules or shading in tables | `booktabs` |

A full line-by-line audit against the Guide — every requirement, and the open items — is in
[`notes/EL_COMPLIANCE.md`](notes/EL_COMPLIANCE.md).

**No anonymised manuscript, and no tracked-changes copy.** EL "follows a single anonymized
review process": reviewers are anonymous to the authors, not the reverse, so there is
nothing to blind. And at the earlier submission a tracked-changes PDF uploaded beside the
clean one became the editor's reading copy.

## Layout: why `3p,10pt`

The tables were laid out for a 468pt text block. `elsarticle`'s `preprint` block is 390pt at
12pt base, so the first build of this folder ran up to 153pt past the right margin.

Narrowing the tables to fit was the wrong fix: a table squeezed to suit a measure is a table
whose numbers no longer match what the generator derived. So the text block moved instead.
Measured across nine class/geometry/font combinations, `3p,10pt` gives **exactly 468pt**,
with no shrinking, no `\resizebox` and no `geometry` override. `\tabcolsep` then drops
6pt → 4pt to clear the residual. Three further fixes came with the class change:

- **URLs.** `\UrlBreaks` extended to every punctuation class, plus `\Urlmuskip` stretch and
  `\emergencystretch`, so two 100-character press-release URLs wrap instead of running
  171pt and 261pt into the margin.
- **Caption spacing.** `3p` sets `\belowcaptionskip` to 0pt, which put the tabular's
  `\toprule` hard against the caption's last line, where it read as an underline.
- **Appendix numbering, since removed.** `elsarticle` folds "Appendix" into
  `\thesection`, so every `Appendix~\ref{...}` rendered "Appendix Appendix A", and it
  left appendix floats running on from the main text where EL wants them numbered
  separately. A preamble override fixed both. It is gone now, along with the appendices
  themselves -- see **Why there is a supplement** below.

## Why there is a supplement

EL limits a contribution to 2,000 words "excluding references" and names no other
exclusion, so on the plain reading an appendix counts against the cap. With Appendices A
and B in the manuscript the strict total was about 2,655 words, and the PDF was 12 pages.
Both appendices are now `src/supplementary.tex`, which EL invites and does not cap. The
content is unchanged by the move; the manuscript is 1,789 words of main text over 7 pages.

The move is the kind that quietly breaks verification, so three things follow from it:

- `bind_numbers.py` reads the manuscript and the supplement **as one body**. 28 of its
  anchors stopped matching the moment the appendix moved -- the numbers were still
  printed, just in the other file. Binding follows the text across the boundary, or a
  move drops numbers out of coverage without anything saying so.
- `check_layout.py` scans **both** logs, and its width probe expands `\input{preamble}`.
  Reading only `manuscript.log` would have reported zero overfull boxes while four tables
  it no longer looked at ran free; and once `\tabcolsep` moved into the shared preamble,
  a probe still reading only `manuscript.tex` fell back to the class default and reported
  two tables overflowing by 4pt that TeX's own log said were fine.
- Table notes carry **no cross-document numbers**. Five of them referenced an object on
  the other side of the split and rendered as `??`; they are reworded in the generators,
  because a literal "Table 1" written into the supplement is a reference nothing checks.

## Gates

`tools/build.sh` runs all of these and exits non-zero if any fails.

| Gate | What it proves |
|---|---|
| `wordcount.py` | EL's caps: 2,000 words, 100-word abstract, 1–7 keywords, ≤6 JEL codes, 3–5 highlights of ≤85 chars. Reports the supplement's length too, so main-text margin bought by moving prose out is visible rather than silent |
| `check_title.py` | Every file restating the title agrees with `manuscript.tex`. Added after a retitle left the superseded title in the submitted `highlights.docx` and on the highlights PDF |
| `bind_numbers.py` | All 85 numeric literals anchored to the phrase they follow and bound to an artifact value; 0 unclaimed |
| `check_tables.py` | All 169 table cells re-derived from the frozen artifacts independently of the generator; 0 blank cells |
| `check_layout.py` | Zero overfull boxes, and every table measured against `\textwidth` with ≥5pt slack |

`check_layout.py` measures table widths *before* placement, so a table edit that eats the
margin shows up as a shrinking slack number rather than a surprise warning.

## Provenance of the numbers

Every number a reader sees traces to a value some artifact computed. `bind_numbers.py`
anchors each literal to the phrase it follows **and** to an artifact value, and fails on any
literal that is neither bound nor explicitly exempt — so a number cannot enter the text
without being bound first. `check_tables.py` re-derives every table cell from the artifacts
independently of the generator that printed them. The artifacts come from `EL/analysis/`,
which reads only frozen captures; `reproduce.sh` at the repository root remains the single
source of truth.

## Open items before submitting

1. **Corresponding author contact details.** EL's submission checklist requires a **full
   postal address and phone number**; `src/title_page.tex` carries only email and ORCID.
   Deliberately not invented here.
2. **Prior-submission disclosure.** `src/cover_letter.tex` carries a commented
   `PLACEHOLDER` paragraph stating the work was previously under review at another Elsevier
   finance journal. Confirm the wording or delete it.
3. **Generative-AI declaration.** It currently names one tool. If anything else contributed
   to preparing the manuscript, add it — the declaration must list every tool used.
4. **Submission fee.** EL charges a **non-refundable USD 125** for new submissions
   (USD 67.50 for a PhD-student contact author or a Research4Life Group B country), payable
   before the paper is considered. Editors may reject without outside review.
5. **Declarations tool.** The competing-interest declaration must also be completed in the
   submission system and uploaded as a `.doc`/`.docx`, separately from the manuscript's own
   declaration section.

Two further notes, not blockers:

- **Appendix word counting.** EL's cap excludes only references. On the strictest reading,
  counting both appendices, the manuscript is about 2,500 words; `wordcount.py` prints that
  figure but gates on the 1,731 main-text figure. `notes/CUTS.md` explains the reading and
  the fallback (move the appendices to supplementary material) if a desk editor disagrees.
- **Margin.** 269 words under the cap, enough to answer a desk query without another cut.
  Re-run `bash tools/build.sh` after any edit; it exits non-zero on a breach.

## Folder layout

```
README.md              this file
src/                   sources only
  manuscript.tex       the EL letter (7 pages; the class choice is documented up top)
  supplementary.tex    additional analyses and prompts -- a separate document, not an
                       appendix; see "Why there is a supplement"
  preamble.tex         shared by both documents, so their geometry cannot drift
  highlights.tex       gated highlights source (3-5 bullets, <=85 chars)
  highlights_doc.tex   printable wrapper -> out/highlights.pdf
  title_page.tex       separate title page
  cover_letter.tex     cover letter
  refs.bib             bibliography
  tables/  figures/    generated by analysis/make_el_{tables,figures}.py -- do not hand-edit
  appendix_prompts.tex the executed prompts, extracted verbatim from capture/agent.py,
                       \input by supplementary.tex
out/                   every generated deliverable, nothing else
submission/            exactly the files to upload; UPLOAD_THESE.md lists them
analysis/              the estimands this paper adds, writing to EL/results/ only
  warranted.py             the Basel single-factor benchmark
  rationales.py            what the models wrote, from the recorded rationales
  discrimination.py        rank correlation against designed credit-quality tier
  make_*_claims.py         -> results/warranted.json, mechanism.json, capital_v2.json
  make_el_tables.py        -> src/tables/
  make_el_figures.py       -> src/figures/
results/               the artifacts the manuscript's numbers bind to
tools/
  wordcount.py             EL format caps
  bind_numbers.py          no number unbound to an artifact
  check_tables.py          every table cell re-derived; no blank cells
  check_layout.py          nothing past the right margin
  make_highlights_docx.py  the editable highlights upload
  make_submission.py       assemble submission/ from the gated build
  build.sh                 build everything, then all four gates
notes/
  EL_COMPLIANCE.md     line-by-line audit against the Guide for Authors
  CUTS.md              the word budget
  REVISION_PLAN.md     what the earlier review asked for and what was done
```
