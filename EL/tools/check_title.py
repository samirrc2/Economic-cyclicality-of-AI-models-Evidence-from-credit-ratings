"""Fail the build when any file restating the paper's title disagrees with the manuscript.

The title is written once, in src/manuscript.tex. Every other place that prints it -- the
title page, the highlights reading copy, the cover letter, the editable .docx -- is a copy,
and copies drift. This paper was retitled and two of them kept the superseded title:
tools/make_highlights_docx.py held it as a module constant, so the .docx that EL actually
receives carried the old title, and src/highlights_doc.tex printed it on the reading PDF.
No existing gate could see either, because nothing compared them.

make_highlights_docx.py now reads the title out of the manuscript instead of restating it.
The .tex files cannot do that without a build-order dependency, so they are gated here:
they may carry the title, but only the current one.

  python3 EL/tools/check_title.py

Exit 0 = every copy agrees; 1 = a copy disagrees, is missing, or no longer prints a title.
"""
from __future__ import annotations
import re, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
MANUSCRIPT = EL / "src" / "manuscript.tex"

# Each file that legitimately prints the title, with the pattern that finds it there.
# Flags are inline and per-file on purpose: the title page's block spans two lines, while
# the highlights title must be matched on one or the pattern swallows the whole preamble.
COPIES = [
    # Title and subtitle sit on two centred lines here, which is deliberate typography;
    # rejoined with ": " they must equal the manuscript title.
    (EL / "src" / "title_page.tex",     r"(?s)\\begin\{center\}(.+?)\\end\{center\}"),
    # The one line directly above the \\[8pt] that separates it from the bullets.
    (EL / "src" / "highlights_doc.tex", r"(?m)^([^%\n]+?)\\\\\[8pt\]"),
    (EL / "src" / "cover_letter.tex",   r"(?s)``(.+?)''"),
]


def norm(x: str) -> str:
    """Compare the words, not the markup: a copy may italicise or line-break the title."""
    # A copy that breaks the title across lines rejoins as "title: subtitle".
    x = re.sub(r"\}\s*\\\\(\[[^\]]*\])?\s*\{", "}: {", x.strip())
    x = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", x)
    x = x.replace("``", '"').replace("''", '"').replace("--", "-")
    x = " ".join(x.replace("{", " ").replace("}", " ").split())
    # Stripping the markup leaves a space before the punctuation it abutted.
    return re.sub(r"\s+([:?!])", r"\1", x).strip(' ".,')


def main() -> int:
    m = re.search(r"\\title\{(.+?)\}\s*$", MANUSCRIPT.read_text(), re.M)
    if not m:
        print(f"  [title] no \\title{{...}} in {MANUSCRIPT.name} -- nothing to gate against")
        return 1
    want = norm(m.group(1))

    bad = []
    for path, pat in COPIES:
        if not path.exists():
            print(f"  [title] {path.name} missing")
            bad.append(path.name)
            continue
        found = re.search(pat, path.read_text())
        if not found:
            # A file that stopped printing the title is reported, not passed over: a
            # pattern that no longer matches looks exactly like a file that agrees.
            print(f"  [title] {path.name}: no title found (pattern no longer matches)")
            bad.append(path.name)
            continue
        got = norm(found.group(1))
        if got != want:
            bad.append(path.name)
            print(f"  [title] {path.name} disagrees")
            print(f"            manuscript: {want}")
            print(f"            {path.name}: {got}")

    if bad:
        return 1
    print(f"  title                 : {len(COPIES)}/{len(COPIES)} copies match the manuscript")
    return 0


if __name__ == "__main__":
    sys.exit(main())
