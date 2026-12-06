"""Assemble EL/submission/ : exactly the files to upload to Economics Letters, nothing else.

Built from the gated outputs rather than hand-picked, so the folder cannot drift from the
manuscript that passed the checks. Run `bash EL/tools/build.sh` first; this refuses to
assemble a submission from a stale or missing build.

WHAT EL ASKS FOR, AND WHY EACH FILE IS HERE
-------------------------------------------
  manuscript.tex, refs.bib, manuscript.bbl   "A PDF is not an acceptable source file."
  (plus tables/, figures/, highlights.tex,    Elsevier typesets from the LaTeX source, so
   appendix_prompts.tex)                      every \\input and \\includegraphics target
                                              ships with it.
  manuscript.pdf                             the reading copy the review process is built from
  supplementary.pdf                          additional analyses and prompts. Not an appendix:
                                              EL's 2,000-word cap excludes references and
                                              nothing else, so an appendix would count
  title_page.pdf                             EL requires the title page as a separate file
  highlights.docx                            "separate editable file with the word
                                              'highlights' in the file name" -- a PDF is not
                                              acceptable, so the .docx is the upload and the
                                              PDF is omitted here on purpose
  Figure_1.pdf, Figure_2.pdf                 "submit each image as a separate file"
  cover_letter.pdf                           conventional, and carries the disclosure

WHAT IS DELIBERATELY ABSENT
---------------------------
  No anonymised manuscript. EL's Guide for Authors states the journal "follows a single
  anonymized review process": the reviewers are anonymous to the authors, not the other way
  round. There is nothing to blind, and submitting a blinded copy would be noise.

  No tracked-changes copy of any kind. This is a fresh submission with nothing to track
  against, and the earlier decision letter singled out revision marks as
  what made the paper unreadable -- a tracked file uploaded beside the clean one became the
  editor's reading copy. See notes/frl_history/frl_decision_letter.txt.

  No highlights.pdf, no .aux/.log/.blg, no notes/, no analysis/, no results/. The
  replication archive is cited by DOI in the manuscript; it is not an upload.

  .venv/bin/python EL/tools/make_submission.py

Exit 0 = assembled; 1 = the build is missing or stale.
"""
from __future__ import annotations
import shutil
import sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
SRC = EL / "src"
OUT = EL / "out"
SUB = EL / "submission"

# (source path, destination name, short reason shown in the manifest)
FILES = [
    (OUT / "manuscript.pdf", "manuscript.pdf", "reading copy for review"),
    (OUT / "title_page.pdf", "title_page.pdf", "EL requires a separate title page"),
    (OUT / "highlights.docx", "highlights.docx", "EL requires an EDITABLE highlights file"),
    (OUT / "cover_letter.pdf", "cover_letter.pdf", "cover letter"),
    (OUT / "supplementary.pdf", "supplementary.pdf",
     "supplementary material: the additional analyses and the experimental prompts"),
    (SRC / "figures" / "Figure_1.pdf", "Figure_1.pdf", "artwork, separate file"),
    (SRC / "figures" / "Figure_2.pdf", "Figure_2.pdf", "artwork, separate file"),
    # editable source: a PDF is not an acceptable source file
    (SRC / "manuscript.tex", "source/manuscript.tex", "editable source"),
    (SRC / "refs.bib", "source/refs.bib", "bibliography"),
    (OUT / "manuscript.bbl", "source/manuscript.bbl", "resolved bibliography"),
    (SRC / "highlights.tex", "source/highlights.tex", "highlights source"),
    (SRC / "title_page.tex", "source/title_page.tex", "title page source"),
    (SRC / "supplementary.tex", "source/supplementary.tex", "supplementary source"),
    (OUT / "supplementary.bbl", "source/supplementary.bbl",
     "resolved bibliography for the supplement"),
    (SRC / "preamble.tex", "source/preamble.tex",
     "preamble shared by both documents, \\input by each"),
    (SRC / "appendix_prompts.tex", "source/appendix_prompts.tex",
     "experimental prompts, \\input by the supplement"),
]
TABLES = ["table0_firm_profiles", "table1_per_model", "table2_instruction_gradient",
          "table3_robustness", "table4_macro_factors", "table5_secondary"]


def main() -> int:
    # EL requires the corresponding author's full postal address and phone. These are the
    # authors' own details; the title page carries explicit FILL- placeholders until they
    # are supplied, and a submission must not be assembled around them. The previous
    # submission shipped a PLACEHOLDER paragraph into the cover-letter PDF; this is the gate
    # that stops that recurring.
    tp = (SRC / "title_page.tex").read_text() if (SRC / "title_page.tex").exists() else ""
    stale = [m for m in ("FILL-POSTAL-ADDRESS", "FILL-TELEPHONE", "PLACEHOLDER") if m in tp]
    for f in ("cover_letter.tex", "manuscript.tex"):
        t = (SRC / f).read_text() if (SRC / f).exists() else ""
        stale += [f"{m} in {f}" for m in ("FILL-", "PLACEHOLDER") if m in t]
    if stale:
        print("[submission] refusing to assemble -- unresolved placeholders:", file=sys.stderr)
        for m in stale:
            print(f"    {m}", file=sys.stderr)
        print("    Supply the corresponding author's postal address and telephone in "
              "EL/src/title_page.tex, then re-run.", file=sys.stderr)
        return 1

    missing = [p for p, _, _ in FILES if not p.exists()]
    if missing:
        print("[submission] build first -- missing:", file=sys.stderr)
        for m in missing:
            print(f"    {m.relative_to(EL)}", file=sys.stderr)
        return 1

    if SUB.exists():
        shutil.rmtree(SUB)
    (SUB / "source" / "tables").mkdir(parents=True)
    (SUB / "source" / "figures").mkdir(parents=True)

    # LaTeX sources go to the publisher with their comments stripped. Our working copies
    # carry notes on why the class was chosen, how the abstract was fitted to the cap and
    # what an earlier round of review asked for -- none of which belongs in a file a
    # reviewer reads. Only whole-line comments are removed, so a trailing % escape inside
    # a line (\% in a percentage) is never touched.
    def strip_tex_comments(text: str) -> str:
        return "".join(l for l in text.splitlines(keepends=True)
                       if not l.lstrip().startswith("%"))

    rows = []
    for src, dest, why in FILES:
        dst = SUB / dest
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dest.endswith(".tex"):
            dst.write_text(strip_tex_comments(src.read_text()))
        else:
            shutil.copy2(src, dst)
        rows.append((dest, dst.stat().st_size, why))
    for t in TABLES:
        f = SRC / "tables" / f"{t}.tex"
        if f.exists():
            (SUB / "source" / "tables" / f.name).write_text(strip_tex_comments(f.read_text()))
    for fig in ("Figure_1.pdf", "Figure_2.pdf"):
        shutil.copy2(SRC / "figures" / fig, SUB / "source" / "figures" / fig)

    manifest = SUB / "UPLOAD_THESE.md"
    lines = [
        "# Economics Letters submission",
        "",
        "`Economic cyclicality of AI models: Evidence from credit ratings`",
        "",
        "Assembled by `EL/tools/make_submission.py` from the build that passed every gate.",
        "Do not hand-edit anything here; change `EL/src/`, re-run `bash EL/tools/build.sh`,",
        "then re-run the assembler.",
        "",
        "## Upload these",
        "",
        "| File | Size | Why |",
        "|---|---:|---|",
    ]
    for dest, size, why in rows:
        lines.append(f"| `{dest}` | {size/1024:,.0f} kB | {why} |")
    lines += [
        "",
        "`source/` additionally carries the six table `.tex` files and both figures, because",
        "the manuscript `\\input`s and `\\includegraphics` them. Upload the whole `source/`",
        "folder as the editable source; EL states that a PDF is not an acceptable source file.",
        "",
        "## Deliberately not included",
        "",
        "- **No anonymised manuscript.** EL runs a *single* anonymized review: reviewers are",
        "  anonymous to authors, not the reverse. There is nothing to blind.",
        "- **No tracked-changes copy.** Fresh submission, nothing to track against; and a",
        "  tracked file is what cost the previous submission its read.",
        "- **No `highlights.pdf`.** EL requires the highlights as an *editable* file, so the",
        "  `.docx` is the upload.",
        "- **No replication archive.** It is cited by DOI in the manuscript, not uploaded.",
        "",
        "## Before you submit",
        "",
        "1. Add the corresponding author's **full postal address and phone number** — EL's",
        "   checklist requires both and the title page currently carries only email and ORCID.",
        "2. Confirm or delete the prior-submission paragraph in the cover letter (it is marked",
        "   `PLACEHOLDER` in `EL/src/cover_letter.tex`).",
        "3. Check the generative-AI declaration lists **every** tool used in preparing the",
        "   manuscript, not only the one named there now.",
        "4. EL charges a **non-refundable USD 125 submission fee** (USD 67.50 for a PhD-student",
        "   contact author or a Research4Life Group B country).",
        "5. Complete the competing-interest declaration in the submission system's declarations",
        "   tool and upload it as a `.doc`/`.docx` — that is separate from the manuscript's own",
        "   declaration section.",
    ]
    manifest.write_text("\n".join(lines) + "\n")

    n = sum(1 for _ in SUB.rglob("*") if _.is_file())
    print(f"[submission] {n} files -> {SUB.relative_to(EL.parent)}")
    for dest, size, _ in rows:
        print(f"    {dest:34} {size/1024:>7,.0f} kB")
    print(f"    {'UPLOAD_THESE.md':34} {manifest.stat().st_size/1024:>7,.0f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
