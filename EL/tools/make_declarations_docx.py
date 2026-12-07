"""Render the manuscript's declaration sections to out/declarations.docx.

Editorial Manager asks for the declarations as a separate submission item. The text must
be the same text the manuscript carries -- a declaration that disagrees with the article's
own declaration section is worse than none -- so nothing here is retyped: the three
sections are extracted from src/manuscript.tex, and any \\ref inside them is resolved from
out/manuscript.aux so "Section~\\ref{sec:design}" becomes "Section 2" rather than shipping
a raw LaTeX macro or a hand-copied number that silently goes stale when a section moves.

This is the same discipline as tools/make_highlights_docx.py, and for the same reason: the
title lived as a module constant there, the paper was retitled, and the .docx EL actually
receives kept the superseded title because nothing compared the two.

  python3 EL/tools/make_declarations_docx.py

Exit 0 = written; 1 = a required section is missing or a \\ref cannot be resolved;
2 = pandoc missing (not a pass).
"""
from __future__ import annotations
import re, shutil, subprocess, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
MS = EL / "src" / "manuscript.tex"
AUX = EL / "out" / "manuscript.aux"
OUT = EL / "out" / "declarations.docx"

# The declaration sections Elsevier asks about, in the order the manuscript carries them.
# Matched on the heading so a renamed section fails loudly instead of being dropped.
WANTED = [
    "Declaration of competing interest",
    "Funding",
    "Declaration of generative AI and AI-assisted technologies in the manuscript "
    "preparation process",
]


def labels() -> dict[str, str]:
    """label -> resolved number, read from the .aux rather than assumed."""
    if not AUX.exists():
        return {}
    return dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", AUX.read_text()))


def clean(body: str, lab: dict[str, str]) -> tuple[str, list[str]]:
    """LaTeX -> plain text. Returns the text and any \\ref it could not resolve."""
    unresolved = []

    def sub_ref(m):
        key = m.group(1)
        if key in lab:
            return lab[key]
        unresolved.append(key)
        return f"<<{key}>>"

    t = body
    t = re.sub(r"\\(?:eq)?ref\{([^}]+)\}", sub_ref, t)
    t = re.sub(r"\\citep?\{[^}]*\}", "", t)
    t = re.sub(r"\\url\{([^}]+)\}", r"\1", t)
    t = re.sub(r"\\href\{([^}]+)\}\{([^}]*)\}", r"\2 (\1)", t)
    t = t.replace("``", '"').replace("''", '"').replace("~", " ")
    t = re.sub(r"\\emph\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", "", t)
    t = t.replace("{", "").replace("}", "").replace("\\", "")
    t = re.sub(r"[ \t]+", " ", t)
    return "\n".join(l.strip() for l in t.strip().splitlines()).strip(), unresolved


def main() -> int:
    if shutil.which("pandoc") is None:
        print("  [declarations] pandoc not found -- cannot write the editable .docx")
        return 2
    if not MS.exists():
        print(f"  [declarations] {MS} missing")
        return 1
    src = MS.read_text()
    lab = labels()
    if not lab:
        print("  [declarations] out/manuscript.aux absent -- build first, so that any "
              "\\ref in a declaration resolves to a number")
        return 1

    parts, bad = [], []
    for head in WANTED:
        m = re.search(r"\\section\*\{" + re.escape(head) + r"\}(.*?)(?=\\section|\\appendix|\Z)",
                      src, re.S)
        if not m:
            print(f"  [declarations] section not found in manuscript.tex: {head!r}")
            return 1
        body, unresolved = clean(m.group(1), lab)
        bad += unresolved
        if not body:
            print(f"  [declarations] section is empty: {head!r}")
            return 1
        parts.append((head, body))

    if bad:
        print(f"  [declarations] unresolved cross-reference(s): {sorted(set(bad))}")
        return 1

    # The title is read out of the manuscript, never retyped here. A title typed into a
    # generator is what left the superseded one in the submitted highlights.docx.
    tm = re.search(r"\\title\{(.+?)\}\s*$", src, re.M)
    if not tm:
        print("  [declarations] no \\title{...} in manuscript.tex")
        return 1
    title, _ = clean(tm.group(1), lab)

    md = "# Declarations\n\n"
    md += f"{title}\n\n"
    for head, body in parts:
        md += f"## {head}\n\n{body}\n\n"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path("/tmp/_el_declarations.md")
    tmp.write_text(md)
    subprocess.run(["pandoc", str(tmp), "-o", str(OUT)], check=True)
    print(f"  declarations.docx     : {len(parts)} sections, "
          f"{sum(len(b.split()) for _, b in parts)} words, every \\ref resolved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
