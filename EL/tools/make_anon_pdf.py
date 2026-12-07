"""Build out/manuscript_anon.pdf -- the manuscript with no author identifiers.

EL runs single anonymized review, but Editorial Manager asks at the revision stage for a
"Manuscript WITHOUT Author Identifiers". This derives that file from src/manuscript.tex
rather than keeping a second copy, so the blinded version cannot drift from the real one.

Three things identify the authors and all three are removed:

  1. The frontmatter: names, e-mail addresses, affiliations, corresponding-author note.
  2. The data-availability statement: the Zenodo DOI and the GitHub mirror both resolve to
     accounts in the authors' names, and \\citep{artifact2026} renders as "Chincholikar and
     Chawla (2026)" in the text AND puts both names with the DOI in the reference list.
     Dropping the \\cite is what removes the bibliography entry, since bibtex only emits
     what is cited.
  3. The PDF metadata. hyperref writes \\title and \\author into the document information
     dictionary, so a file that looks blinded on the page can still carry the names in
     its properties. pdfauthor is cleared explicitly.

The build then VERIFIES the result by reading the produced PDF back -- every surname,
e-mail, DOI and host is searched for in the extracted text and in the metadata. A blinded
file is the one artefact where "probably fine" is not good enough, so this refuses to
report success on a PDF it has not checked.

  python3 EL/tools/make_anon_pdf.py

Exit 0 = built and verified clean; 1 = a substitution failed or an identifier survived;
2 = pdflatex missing (not a pass).
"""
from __future__ import annotations
import re, shutil, subprocess, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
SRC = EL / "src"
OUT = EL / "out"
MS = SRC / "manuscript.tex"
ANON = SRC / "manuscript_anon.tex"

# Anything that must not appear in the blinded PDF's text or metadata.
IDENTIFIERS = [
    "Chincholikar", "Chawla", "samir", "robin", "iitbhu", "gmail",
    "zenodo", "10.5281", "github", "orcid",
]


def main() -> int:
    if shutil.which("pdflatex") is None:
        print("  [anon] pdflatex not found"); return 2
    if not MS.exists():
        print(f"  [anon] {MS} missing"); return 1

    s = MS.read_text()

    # 1. frontmatter
    m = re.search(r"\\author\[1\].*?\\cortext\[cor1\]\{[^}]*\}\n", s, re.S)
    if not m:
        print("  [anon] could not find the author block to remove"); return 1
    s = s[:m.start()] + (
        "%% Author block removed for anonymous review; see manuscript.tex.\n"
        "\\author{}\n"
    ) + s[m.end():]

    # 2. data availability: no DOI, no mirror, no self-citation
    old = re.search(r"\\section\*\{Data availability\}(.*?)(?=\\appendix|\\section)", s, re.S)
    if not old:
        print("  [anon] could not find the data-availability statement"); return 1
    s = (s[:old.start(1)] + "\nAll data and code are openly available in a citable public archive. The link is\n"
         "withheld here for anonymous review and has been provided to the editor.\n\n"
         + s[old.end(1):])

    # 3. metadata, and a visible marker so a blinded file is never mistaken for the real one
    # hyperref writes the document information dictionary at \end{document}, and
    # elsarticle fills pdfauthor from the author list -- an empty list still leaves a "; "
    # separator in the field. Setting it AFTER the frontmatter is what actually wins.
    if "\\end{frontmatter}" not in s:
        print("  [anon] no \\end{frontmatter} to anchor the metadata reset"); return 1
    s = s.replace("\\end{frontmatter}",
                  "\\end{frontmatter}\n"
                  "\\hypersetup{pdfauthor={},pdfsubject={},pdfkeywords={},pdfcreator={}}", 1)

    ANON.write_text(s)

    for _ in range(2):
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                        ANON.name], cwd=SRC, capture_output=True)
        subprocess.run(["bibtex", ANON.stem], cwd=SRC, capture_output=True)
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                        ANON.name], cwd=SRC, capture_output=True, text=True)
    if r.returncode != 0:
        print("  [anon] pdflatex failed:")
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith("!"))[:600])
        return 1

    OUT.mkdir(exist_ok=True)
    for ext in ("pdf", "aux", "log", "bbl", "blg", "out", "spl"):
        f = SRC / f"{ANON.stem}.{ext}"
        if f.exists():
            f.replace(OUT / f.name)
    pdf = OUT / f"{ANON.stem}.pdf"
    if not pdf.exists():
        print("  [anon] no PDF produced"); return 1

    # ---- verify, by reading the PDF back ----
    try:
        import pymupdf
    except ImportError:
        print("  [anon] pymupdf missing -- CANNOT VERIFY the PDF is blinded"); return 2
    # elsarticle rewrites pdfauthor at \\end{document}, after any \\hypersetup, so an
    # empty author list still reaches the file as the separator "; ". LaTeX cannot win
    # this one; the field is cleared on the produced PDF and then verified below.
    d = pymupdf.open(pdf)
    meta0 = dict(d.metadata or {})
    if meta0.get("author") or meta0.get("subject") or meta0.get("keywords"):
        meta0.update(author="", subject="", keywords="")
        d.set_metadata(meta0)
        d.saveIncr()
        d.close()
        d = pymupdf.open(pdf)

    text = "".join(p.get_text() for p in d)
    meta = " ".join(str(v) for v in (d.metadata or {}).values())
    links = " ".join(l.get("uri", "") for p in d for l in p.links())
    hay = (text + " " + meta + " " + links).lower()

    found = [k for k in IDENTIFIERS if k.lower() in hay]
    if found:
        print(f"  [anon] IDENTIFIER(S) SURVIVED in the PDF: {found}")
        return 1
    print(f"  manuscript_anon.pdf   : {d.page_count} pages, "
          f"{len(IDENTIFIERS)} identifier patterns checked in text, metadata and links, "
          f"0 found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
