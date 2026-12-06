"""Economics Letters compliance gate for EL/src/manuscript.tex.

EL's Guide for Authors sets caps the earlier target did not have to meet:

  main text   2,000 words   "Contributions are usually limited to 2,000 words
                             excluding references"
  abstract      100 words   "does not exceed 100 words"
  keywords       1-7        avoid multi-word keywords using "and"/"of"
  JEL codes    up to 6      "provide up to 6 standard JEL classification codes"
  highlights   3-5 bullets  each a maximum of 85 characters including spaces

The 2,000-word rule names only references as excluded, so this script reports TWO
totals: a `strict` figure that counts everything in the manuscript but the references,
and the `main-text` figure (excluding abstract, keywords, highlights, tables, figures,
captions and declarations). The cap is checked against main text; the strict figure is
printed so the margin under a harsher reading is visible rather than assumed.

Because EL names no exclusion beyond references, an appendix would count against the
cap. The additional analyses and the experimental prompts are therefore a separate
supplementary document, which EL invites and does not cap. Its length is reported here
so that moving text into it to buy main-text margin stays visible rather than silent --
the word total of the two documents together is printed alongside.

Counting method is inherited deliberately from paper/tools/wordcount.py: texcount on
a stripped copy, plus 3.5 words per citation command, because texcount scores
\\citep{...} as zero but it renders as "(Author et al., 2024)". Two earlier hand-rolled
counters on this paper were wrong in opposite directions and both were used to make
decisions. Do not hand-roll it.

  python3 EL/tools/wordcount.py
"""
from __future__ import annotations
import re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # .../EL
SRC = ROOT / "src" / "manuscript.tex"

CAP = 2000              # EL: main text
ABSTRACT_CAP = 100      # EL: abstract
KEYWORD_MIN, KEYWORD_MAX = 1, 7
JEL_CAP = 6
HL_MIN, HL_MAX, HL_CHARS = 3, 5, 85
WORDS_PER_CITE = 3.5

EXCLUDE = (r'\\begin\{abstract\}.*?\\end\{abstract\}',
           r'\\begin\{highlights\}.*?\\end\{highlights\}',
           r'\\begin\{keywords?\}.*?\\end\{keywords?\}',
           r'\\begin\{table\}.*?\\end\{table\}',
           r'\\begin\{figure\}.*?\\end\{figure\}',
           r'\\section\*\{Declaration.*?(?=\\section|\\appendix|\Z)',
           r'\\section\*\{Funding.*?(?=\\section|\\appendix|\Z)',
           r'\\section\*\{Data availability.*?(?=\\section|\\appendix|\Z)',
           r'\\input\{[^}]*\}')

# The strict reading drops only what EL names: the reference list. Front matter,
# captions, declarations and appendices all stay in.
EXCLUDE_STRICT = (r'\\input\{[^}]*\}',)


def _texcount() -> str | None:
    tc = shutil.which("texcount") or str(Path.home() /
         "Library/TinyTeX/bin/universal-darwin/texcount")
    return tc if Path(tc).exists() else None


def _count(body: str, tc: str) -> tuple[int, int, int]:
    """-> (total, texcount words, citation count)"""
    n_cite = len(re.findall(r'\\cite[a-z]*\{', body))
    tmp = Path("/tmp/_el_maintext.tex")
    tmp.write_text("\\documentclass{article}\\usepackage{natbib}\\begin{document}\n"
                   + body + "\n\\end{document}\n")
    out = subprocess.run([tc, "-brief", str(tmp)], capture_output=True, text=True).stdout
    m = re.match(r'\s*(\d+)', out)
    if not m:
        raise RuntimeError(f"could not parse texcount output: {out[:120]}")
    w = int(m.group(1))
    return w + round(n_cite * WORDS_PER_CITE), w, n_cite


def _verdict(n: int, cap: int, label: str) -> bool:
    over = n > cap
    print(f"  {label:<22}: {n}  cap {cap} -> "
          f"{'OVER by ' + str(n - cap) if over else 'under by ' + str(cap - n)}")
    return over


def main() -> int:
    if not SRC.exists():
        print(f"[wc] {SRC} not present in this copy"); return 2
    tc = _texcount()
    if tc is None:
        print("[wc] texcount not installed (tlmgr install texcount)"); return 2

    src = SRC.read_text()
    m = re.search(r'\\begin\{document\}', src)
    doc = src[m.end():] if m else src
    ap = re.search(r'\\appendix', doc)
    main_body = doc[:ap.start()] if ap else doc
    for pat in EXCLUDE:
        main_body = re.sub(pat, '', main_body, flags=re.S)

    strict_body = doc
    for pat in EXCLUDE_STRICT:
        strict_body = re.sub(pat, '', strict_body, flags=re.S)

    total, words, cites = _count(main_body, tc)
    print(f"  texcount body         : {words}")
    print(f"  + {cites} citations        : {round(cites * WORDS_PER_CITE)}")
    bad = _verdict(total, CAP, "EL main text")

    strict_total, _, _ = _count(strict_body, tc)
    print(f"  (strict, everything but references: {strict_total} -- reported, not gated)")

    # Not capped by EL, but reported: text moved here still has to be read, and a
    # main-text figure that only falls because prose was shifted into an uncounted file
    # should be visible as exactly that.
    supp = SRC.parent / "supplementary.tex"
    if supp.exists():
        s_text = supp.read_text()
        # It is a standalone document, so take what lies between its own \begin and
        # \end{document}: _count supplies the wrapper, and a nested one breaks texcount.
        sm = re.search(r'\\begin\{document\}', s_text)
        s_body = s_text[sm.end():] if sm else s_text
        s_body = s_body.split("\\end{document}")[0]
        for pat in EXCLUDE_STRICT:
            s_body = re.sub(pat, '', s_body, flags=re.S)
        s_total, _, _ = _count(s_body, tc)
        print(f"  supplement            : {s_total}  (not capped by EL)")
        print(f"  (both documents together: {strict_total + s_total})")
    else:
        print("  supplement            : supplementary.tex absent")

    am = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', src, flags=re.S)
    if am is None:
        print("  abstract              : NOT FOUND -- cap unchecked"); bad = True
    else:
        a = re.sub(r'\\[a-zA-Z]+\*?(\[[^\]]*\])?', ' ', am.group(1))
        a = re.sub(r'[{}$\\]', ' ', a)
        n_abs = len([x for x in a.split() if any(c.isalnum() for c in x)])
        bad |= _verdict(n_abs, ABSTRACT_CAP, "abstract")

    km = re.search(r'\\begin\{keywords?\}(.*?)\\end\{keywords?\}', src, flags=re.S)
    if km is None:
        print("  keywords              : NOT FOUND -- cap unchecked"); bad = True
    else:
        kw_block = km.group(1)
        jm = re.search(r'\\JEL(.*)$', kw_block, flags=re.S)
        kw_text = kw_block[:jm.start()] if jm else kw_block
        kws = [x.strip() for x in kw_text.split(r'\sep') if x.strip()]
        out_of_range = not (KEYWORD_MIN <= len(kws) <= KEYWORD_MAX)
        bad |= out_of_range
        print(f"  keywords              : {len(kws)}  allowed {KEYWORD_MIN}-{KEYWORD_MAX} -> "
              f"{'OUT OF RANGE' if out_of_range else 'ok'}")
        # EL asks authors to avoid keywords joined by "and"/"of".
        joined = [k for k in kws if re.search(r'\b(and|of)\b', k)]
        if joined:
            print(f"    note: EL discourages keywords containing and/of -> {joined}")

        if jm is None:
            print("  JEL codes             : NOT FOUND -- EL asks for up to 6"); bad = True
        else:
            jel = [x.strip() for x in jm.group(1).split(r'\sep') if x.strip()]
            bad |= _verdict(len(jel), JEL_CAP, "JEL codes")
            badfmt = [j for j in jel if not re.fullmatch(r'[A-Z]\d{2}', j)]
            if badfmt:
                print(f"    note: not in standard JEL form (letter + 2 digits) -> {badfmt}")
                bad = True

    # Highlights live in their own file: EL requires them as a separate upload.
    hl = ROOT / "src" / "highlights.tex"
    if not hl.exists():
        print("  highlights            : src/highlights.tex missing"); bad = True
    else:
        items = re.findall(r'\\item\s+(.*?)(?=\n\s*\\item|\n\s*\\end|\Z)',
                           hl.read_text(), flags=re.S)
        items = [re.sub(r'\s+', ' ', i).strip() for i in items if i.strip()]
        n_bad = not (HL_MIN <= len(items) <= HL_MAX)
        bad |= n_bad
        print(f"  highlights            : {len(items)}  allowed {HL_MIN}-{HL_MAX} -> "
              f"{'OUT OF RANGE' if n_bad else 'ok'}")
        for i, it in enumerate(items, 1):
            # Count what a reader sees, not the LaTeX: strip markup and quote macros.
            plain = it.replace("``", '"').replace("''", '"')
            plain = re.sub(r'\\[a-zA-Z]+\*?(\[[^\]]*\])?', '', plain)
            plain = re.sub(r'[{}$]', '', plain).strip()
            n = len(plain)
            if n > HL_CHARS:
                print(f"    {i}: {n} chars  OVER by {n - HL_CHARS}  | {plain}")
                bad = True
            else:
                print(f"    {i}: {n} chars  ok")

    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
