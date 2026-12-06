"""Render src/highlights.tex to out/highlights.docx.

EL requires the highlights as "a separate editable file in the online submission system
with the word 'highlights' included in the file name", and separately states that a PDF
is not an acceptable source file. out/highlights.pdf is therefore a reading copy, not a
submittable one; this produces the editable .docx that actually gets uploaded.

It reads the same src/highlights.tex that tools/wordcount.py gates for the 3-5 bullet
count and the 85-character limit, so the uploaded file cannot drift from the gated one.
Mirrors the recipe in paper/tools/build_word.sh, pointed at EL's standalone source
rather than at a highlights environment inside the manuscript.

  python3 EL/tools/make_highlights_docx.py

Exit 0 = written; 1 = source malformed; 2 = pandoc missing (not a pass).
"""
from __future__ import annotations
import re, shutil, subprocess
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
SRC = EL / "src" / "highlights.tex"
OUT = EL / "out" / "highlights.docx"
MANUSCRIPT = EL / "src" / "manuscript.tex"


def title() -> str:
    """Read the title out of the manuscript rather than restating it here.

    A title typed into this script is a hand-maintained duplicate of one the
    manuscript already carries, and it drifted exactly that way: the paper was
    retitled and the .docx kept shipping the superseded title, which no gate
    could see because nothing compared the two.
    """
    m = re.search(r"\\title\{(.+?)\}\s*$", MANUSCRIPT.read_text(), re.M)
    if not m:
        raise SystemExit(f"  [highlights] no \\title{{...}} in {MANUSCRIPT}")
    return clean(m.group(1))


def clean(x: str) -> str:
    x = re.sub(r"\\%", "%", " ".join(x.split()))
    x = x.replace("``", '"').replace("''", '"')
    x = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", "", x)
    return x.replace("$", "").replace("{", "").replace("}", "").strip()


def main() -> int:
    if shutil.which("pandoc") is None:
        print("  [highlights] pandoc not found -- cannot write the editable .docx"); return 2
    if not SRC.exists():
        print(f"  [highlights] {SRC} missing"); return 1

    items = re.findall(r"\\item\s+(.*?)(?=\n\s*\\item|\n\s*\\end|\Z)", SRC.read_text(), re.S)
    bullets = [b for b in (clean(i) for i in items) if b]
    if not bullets:
        print("  [highlights] no \\item bullets found"); return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    md = f"# Highlights\n\n{title()}\n\n" + "\n".join(f"- {b}" for b in bullets) + "\n"
    tmp = Path("/tmp/_el_highlights.md")
    tmp.write_text(md)
    subprocess.run(["pandoc", str(tmp), "-o", str(OUT)], check=True)
    print(f"  highlights.docx       : {len(bullets)} bullets, "
          f"longest {max(len(b) for b in bullets)} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
