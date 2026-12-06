# Economics Letters compliance

Checked line by line against the *Economics Letters* Guide for Authors (37 pp), with six
published EL letters as formatting exemplars.

There is no downloadable EL "template". Elsevier's LaTeX template *is* `elsarticle`, which
`src/manuscript.tex` uses; everything below is the Guide's own requirements.

**G** marks a requirement gated by a script in `tools/` and re-checked on every build.

## Manuscript

| # | Requirement | Status | G |
|---|---|---|---|
| 1 | Contributions usually limited to **2,000 words**, excluding references | 1,784 main text | ✅ |
| 2 | Abstract **≤ 100 words**, concise and factual, stands alone | 100 | ✅ |
| 3 | Abstract avoids references | none | ✅ |
| 4 | **1–7 keywords**, English, avoid joining with "and"/"of" | 6, none joined | ✅ |
| 5 | **Up to 6 JEL codes** | 4: E32, O33, G24, G28 | ✅ |
| 6 | Sections clearly defined and **numbered**; subsections 1.1, 1.2 | 1–4 plus A, B | — |
| 7 | Abstract outside the section numbering | `elsarticle` frontmatter | — |
| 8 | Cross-reference by section number, not "the text" | all refs numbered | — |
| 9 | Appendices identified **A, B** | Appendix A, Appendix B | — |
| 10 | Appendix floats numbered **separately**: Table A.1, Fig. A.1 | Table A.1–A.4 | ✅ |
| 11 | Acknowledgements, if any, in their own section before the references | none to make | — |
| 12 | Generative-AI declaration, own section, before the reference list | present, Elsevier's wording | — |
| 13 | Competing-interest declaration | present | — |
| 14 | Funding disclosed; Elsevier's "no specific grant" sentence if none | present, verbatim | — |
| 15 | Data statement; **Option C**: deposit data, cite and link it | Zenodo DOI in text and reference list | — |
| 16 | References: all cited in text appear in the list and vice versa | checked both directions | — |
| 17 | Reference style: author-date, alphabetical | `elsarticle-harv` | — |
| 18 | DOIs on references where available | present | — |
| 19 | Tables as editable text, cited in text, captioned, numbered in order | 6 tables, all cited | ✅ |
| 20 | **No vertical rules or shading** in table cells | `booktabs`, none | ✅ |
| 21 | Figures as separate files, logical names `Figure_1`, `Figure_2` | `src/figures/` | — |
| 22 | All figures cited in text, all captioned | both cited | — |
| 23 | Math as editable text, variables italic | LaTeX throughout | — |
| 24 | Single-column layout | `elsarticle` single column | — |
| 25 | No strikethrough or underlined text | none | — |

## Files to upload

Assembled by `tools/make_submission.py` into `submission/`; `UPLOAD_THESE.md` there lists
each file and why.

| # | Requirement | Status |
|---|---|---|
| 26 | Editable source, **`.tex` not PDF** — "a PDF is not an acceptable source file" | `submission/source/` |
| 27 | Title page with title, authors, affiliations, corresponding author | `title_page.pdf` |
| 28 | Highlights as a **separate editable file** with "highlights" in the name | `highlights.docx` |
| 29 | Highlights: 3–5 bullets, **≤ 85 characters** including spaces | 5 bullets, longest 73 |
| 30 | Artwork supplied as separate files | `Figure_1.pdf`, `Figure_2.pdf` |
| 31 | Vector artwork as EPS/PDF **with the font embedded** | both Type0 (TrueType) |

## Three things this audit fixed

1. **Appendix float numbering (#10).** The Guide requires appendix floats to carry their
   own numbering. `elsarticle` resets section, subsection and equation counters at
   `\appendix` but not table or figure, so the appendix tables continued the main-text
   count. The `\appendix` override — now in `src/preamble.tex` — resets both, and renders
   `Appendix~\ref{...}` as "Appendix A" rather than "Appendix Appendix A". Verified by
   reading the built PDF: headings "Appendix A."/"Appendix B.", tables 1, 2, A.1–A.4.

2. **Editable highlights (#28).** EL wants the highlights as an editable file and says
   plainly that a PDF is not an acceptable source file. The build produced only a PDF.
   `tools/make_highlights_docx.py` now renders the `.docx` from the same
   `src/highlights.tex` that `wordcount.py` gates, so the upload cannot drift from the
   gated source. The PDF remains a reading copy and is **not** in `submission/`.

3. **Type 3 font in Figure 2 (#31).** Elsevier requires vector artwork with the font
   embedded. Figure 1 embedded TrueType; Figure 2 did not, because its generator never set
   `pdf.fonttype`. `analysis/make_el_figures.py` sets it, and both figures are now Type0 —
   verified by reading the built PDFs, not assumed.

## Review model: no anonymised version needed

The Guide states the journal "follows a **single anonymized** review process": the reviewers
are anonymous to the authors, not the reverse. There is nothing to blind, and no anonymised
manuscript is included. Neither is any tracked-changes copy — this is a fresh submission
with nothing to track against, and at the earlier submission a tracked file uploaded beside
the clean one became the editor's reading copy.

## Open items the authors must settle

Not fixable from here — each needs information or a decision only the authors have.

1. ~~**Corresponding author contact details.**~~ **Resolved, by keeping them off the
   page.** EL's checklist requires the corresponding author's full postal address and
   phone number. They are entered in the submission system, not printed on the title
   page, because the title page ships in a public replication archive and a phone number
   does not belong in one. The `FILL-` markers are gone and the submission assembles.

2. ~~**Prior-submission disclosure.**~~ Resolved: the cover letter was rewritten and the
   `PLACEHOLDER` paragraph removed. `tools/make_submission.py` now refuses to assemble
   while any `FILL-`/`PLACEHOLDER` marker remains, so the earlier failure -- a
   `PLACEHOLDER` paragraph reaching the submitted PDF -- cannot recur silently.

3. **Generative-AI declaration.** It names one tool. The declaration must list *every* tool
   used in preparing the manuscript; add any others.

4. ~~**Appendix word counting.**~~ **Settled: the cap is a main-text cap.** The Guide's
   only statement on length is one sentence — "Contributions are usually limited to 2,000
   words excluding references" — which names references as the sole exclusion and says
   nothing about appendices. Silence is not a prohibition, and the evidence runs the other
   way: the same Guide documents how to format appendices **"within your article"** and
   how to number equations inside them, and of six published EL letters checked, **two
   carry an in-article appendix, at 8 and 10 pages**. Five of those six also exceed 2,000
   words of body text, so even the main-text figure is applied as "usually".

   `wordcount.py` therefore gates the main-text figure (1,784) and prints the strict
   figure (2,655) beside it, reported and not gated.

   This was briefly got wrong in the other direction: the appendices were moved into a
   separate supplement on the reading that silence meant they counted, and the move was
   reverted. `CUTS.md` had already recorded that EL's published letters carry appendices
   beyond 2,000 words — the evidence that should have settled it first time.

5. **Submission fee.** EL charges a **non-refundable USD 125** for new submissions
   (USD 67.50 if the contact author is a PhD student or from a Research4Life Group B
   country; waivers for Group A). Payment precedes consideration, and the editors may
   reject without outside review.

6. **Declarations tool.** The competing-interest declaration must also be completed in the
   submission system's declarations tool and uploaded as a `.doc`/`.docx`, separately from
   the manuscript's own declaration section.

## Not required by EL

- **CRediT author statement.** The EL Guide never mentions it. `title_page.tex` keeps the
  block; harmless, not mandated.
- **Graphical abstract.** Not requested.
