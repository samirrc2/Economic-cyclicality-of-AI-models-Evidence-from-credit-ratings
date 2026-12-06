# Economics Letters template compliance

Checked line by line against `~/Desktop/NIW/Other/EL/Guide for authors - Economics
Letters - ISSN 0165-1765 _ ScienceDirect.com by Elsevier.pdf` (37 pp), with the six
published EL letters in the same folder as formatting exemplars.

There is no downloadable EL "template" as such. Elsevier's LaTeX template *is*
`elsarticle`, which is what `src/manuscript.tex` uses; everything below is the Guide's
own requirements.

Columns: **G** = gated by a script in `tools/` and re-checked on every build.

## Manuscript

| # | Requirement | Status | G |
|---|---|---|---|
| 1 | Contributions usually limited to **2,000 words**, excluding references | 1,987 | ✅ |
| 2 | Abstract **≤ 100 words**, concise and factual, stands alone | 96 | ✅ |
| 3 | Abstract avoids references; any that are essential cited in full | 0 citations in abstract | ✅ |
| 4 | **1–7 keywords**, English, avoid joining with "and"/"of" | 6, none joined | ✅ |
| 5 | **Up to 6 JEL codes** | 6: G24 G21 G28 E32 O33 C45 | ✅ |
| 6 | Sections clearly defined and **numbered**; subsections 1.1, 1.2 | 1–4 plus A, B | — |
| 7 | Abstract outside the section numbering | `elsarticle` frontmatter | — |
| 8 | Cross-reference by section number, not "the text" | all refs numbered | — |
| 9 | Appendices identified **A, B** | Appendix A, Appendix B | — |
| 10 | Appendix floats numbered **separately**: Table A.1, Fig. A.1 | **fixed** — see below | ✅ |
| 11 | Acknowledgements, if any, in their own section before the references | none to make | — |
| 12 | Generative-AI declaration, own section, before the reference list | present, Elsevier's wording | — |
| 13 | Competing-interest declaration | present | — |
| 14 | Funding disclosed; Elsevier's exact "no specific grant" sentence if none | present, verbatim | — |
| 15 | Data statement; **Option C**: deposit data, cite and link it | Zenodo DOI cited in text and in the reference list | — |
| 16 | References: all cited in text appear in the list and vice versa | checked both directions | ✅ |
| 17 | Reference style: author-date, alphabetical; format not strict at submission | `elsarticle-harv` | — |
| 18 | DOIs on references where available | present | — |
| 19 | Tables as editable text, cited in text, captioned, numbered in order | 4 tables, all cited | ✅ |
| 20 | **No vertical rules or shading** in table cells | `booktabs`, none | ✅ |
| 21 | Figures as separate files, logical names `Figure_1`, `Figure_2` | `src/figures/` | — |
| 22 | All figures cited in text, all captioned | both cited | ✅ |
| 23 | Math as editable text, variables italic | LaTeX throughout | — |
| 24 | Single-column layout (double column is LaTeX-only anyway) | `elsarticle` single column | — |
| 25 | No strikethrough or underlined text | none | — |

## Files to upload

| # | Requirement | Status |
|---|---|---|
| 26 | Editable source, **`.tex` not PDF** — "a PDF is not an acceptable source file" | `src/*.tex` + `refs.bib` + `manuscript.bbl` |
| 27 | Title page with title, author names, affiliations, corresponding author | `src/title_page.tex` → `out/title_page.pdf` |
| 28 | Highlights as a **separate editable file** with "highlights" in the name | `out/highlights.docx` — **added**, see below |
| 29 | Highlights: 3–5 bullets, **≤ 85 characters** including spaces | 5 bullets, longest 78 |
| 30 | Artwork supplied as separate files | `src/figures/Figure_1.pdf`, `Figure_2.pdf` |
| 31 | Vector artwork as EPS/PDF **with the font embedded** | ⚠️ **Figure_2.pdf fails** — see below |

## What this audit changed

1. **Appendix table numbering (#10).** The Guide requires appendix floats to carry their
   own numbering — "Table A.1; Fig. A.1". `elsarticle` resets the section, subsection and
   equation counters at `\appendix` but not table or figure, so the two appendix tables
   continued the main-text count and printed as **Table A.3 and Table A.4** after Table 1
   and Table 2. The `\appendix` override in the preamble now resets both counters; they
   are **Table A.1 and Table A.2**, and the in-text references follow.

2. **Editable highlights (#28).** EL wants the highlights as an editable file and says
   plainly that a PDF is not an acceptable source file. The build produced only
   `out/highlights.pdf`. `tools/make_highlights_docx.py` now renders `out/highlights.docx`
   from the same `src/highlights.tex` that `wordcount.py` gates, so the uploaded file
   cannot drift from the gated one. The PDF stays as a reading copy.

## Open items the authors must settle

These are not fixable from here — they need information or a decision only the authors have.

1. **Corresponding author contact details.** EL's submission checklist requires the
   corresponding author's **full postal address and phone number**, not just an email.
   `src/title_page.tex` gives affiliation as "Independent researcher, New York, USA" with
   an email and ORCID — no street address, no phone. The Guide also asks for the "full
   name and postal address of each affiliation, including the country name". These are
   deliberately **not invented here**; add them to `title_page.tex` before submitting, or
   supply them in the submission system.

2. **Figure_2.pdf carries a Type 3 font (#31).** Elsevier asks for vector artwork with the
   font embedded; Figure_1.pdf embeds TrueType (Type0), Figure_2.pdf does not — it is
   Type 3. This is **inherited from `paper/`, not introduced here**: the two files are
   byte-identical copies, and `paper/src/figures/Figure_2.pdf` has the same problem, so
   the FRL submission carries it too.

   It is a **stale artifact**, verified rather than assumed: `analysis/make_figures.py`
   sets `"pdf.fonttype": 42` with the comment "embed TrueType (no Type-3)", and
   regenerating both figures from the current generator produces Type0 for each. The
   committed Figure_2.pdf predates that fix.

   The fix belongs in `paper/`, not here — regenerate into `paper/src/figures/`, then
   re-copy to `EL/src/figures/` so `tools/check_assets.py` stays green. That changes an
   artifact of the FRL submission, so it was not done unasked.

3. **Table notes sit in the caption, not below the table body.** The Guide says "place any
   table notes below the table body"; Table 1's "†interval includes zero" and the column
   definitions are inside the caption instead. This is a guideline rather than a hard rule
   and is common in Elsevier finance papers, but it is a divergence. Fixing it means
   editing `paper/src/tables/table1_per_model.tex` — change `paper/` first, re-run
   `verify_tables.py`, then re-copy.

4. **Table 1 Panel B column gap.** Panels A and B share one eight-column spec and Panel A's
   "Resid. (95% CI)" column is much wider than anything in Panel B, leaving a gap between
   "Spread" and "Default". Inherited: the FRL build renders it identically.

5. **Submission fee.** EL charges a **non-refundable USD 125** for new submissions
   (USD 67.50 if the contact author is a PhD student, or from a Research4Life Group B
   country; waivers for Group A). Payment precedes consideration, and the editors may
   reject without outside review.

6. **Declarations tool.** EL requires the competing-interest declaration to be completed in
   the submission system's declarations tool and uploaded as a `.doc`/`.docx`, separately
   from the manuscript's own declaration section. A submission-system step, not a file in
   this folder.

## Not required by EL

- **CRediT author statement.** The EL Guide never mentions it — FRL did. `title_page.tex`
  keeps the CRediT block; it is harmless, not mandated.
- **Anonymized manuscript.** EL is single-anonymized: reviewers are anonymous, authors are
  not. `paper/` carries `manuscript_anonymous.*` for FRL's double-blind process; `EL/`
  deliberately has no equivalent.
- **Graphical abstract.** Not requested by EL.
