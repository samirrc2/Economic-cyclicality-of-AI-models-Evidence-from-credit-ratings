"""Fail the build if anything runs past the right margin.

This exists because the first EL build shipped two inches of overflow and nobody
would have known from the output alone: pdflatex reports an overfull \\hbox as a
warning, the PDF renders, and the tables simply ran off the page. The tables were
authored for cas-sc's 468pt text block and elsarticle's `preprint` block is 390pt.

Two independent checks, because they fail in different ways:

1. **Log scan.** Every `Overfull \\hbox` in the manuscript log, with its size. TeX is
   authoritative here -- it reports a box as overfull when it exceeds the measure by
   more than \\hfuzz (0.1pt), so zero overfull boxes means nothing exceeds the measure.
   A PDF ink-extent measurement cannot replace this: glyph bounding boxes carry side
   bearings, so a correctly justified line measures 1-2pt past the block edge and a
   threshold loose enough to ignore that is too loose to catch a real 4pt overflow.

2. **Table width probe.** Compiles each table's tabular into a box under this
   manuscript's own class options and compares its natural width to \\textwidth. This
   catches a table that is about to overflow *before* it is placed, and reports the
   slack, so a table edit that eats the margin is visible as a shrinking number rather
   than as a sudden warning. It reads the class options out of manuscript.tex, so
   changing the class here changes what is measured.

  python3 EL/tools/check_layout.py

Exit 0 = no overfull boxes and every table fits; 1 = something overflows; 2 = the
manuscript has not been built, or pdflatex is missing (not a pass).
"""
from __future__ import annotations
import re, shutil, subprocess, sys
from pathlib import Path

EL = Path(__file__).resolve().parent.parent
SRC = EL / "src"
# Both documents are scanned. The appendix tables moved into the supplement, so a log
# scan that read only manuscript.log would report "overfull boxes: 0" while four tables
# it no longer looks at could be running into the margin.
LOGS = [EL / "out" / "manuscript.log", EL / "out" / "supplementary.log"]
MANUSCRIPT = SRC / "manuscript.tex"
TABLES = ("table0_firm_profiles", "table1_per_model",
          "table2_instruction_gradient", "table3_robustness",
          "table4_macro_factors", "table5_secondary")

# Warn well before a table actually overflows: a caption rewrite or one extra digit
# should not be what discovers the margin.
MIN_SLACK_PT = 5.0


def source() -> str:
    """The manuscript with \\input{preamble} expanded.

    The probe reconstructs the document's own settings in a throwaway file, so it has to
    see the settings wherever they are declared. \\tabcolsep moved into the shared
    preamble when the supplement started using it, and the probe -- still reading only
    manuscript.tex -- silently fell back to the class default of 6pt and reported two
    tables overflowing by 4pt that TeX's own log said were fine.
    """
    text = MANUSCRIPT.read_text()
    inc = SRC / "preamble.tex"
    if "\\input{preamble}" in text:
        if not inc.exists():
            raise RuntimeError("manuscript inputs preamble.tex, which is missing")
        text = text.replace("\\input{preamble}", inc.read_text())
    return text


def class_options() -> str:
    m = re.search(r'\\documentclass\[([^\]]*)\]\{elsarticle\}', source())
    if not m:
        raise RuntimeError("could not read \\documentclass options from manuscript.tex")
    # authoryear changes citation rendering, not the measure, and pulls natbib in.
    return ",".join(o for o in m.group(1).split(",") if o != "authoryear")


def scan_log() -> int:
    worst = 0
    for log in LOGS:
        if not log.exists():
            print(f"  [layout] {log.name} absent -- build first"); return 2
        text = log.read_text(errors="replace")
        boxes = [(float(s), a, b) for s, a, b in
                 re.findall(r'Overfull \\hbox \(([\d.]+)pt too wide\) in paragraph at lines (\d+)--(\d+)',
                            text)]
        boxes += [(float(s), a, b) for s, a, b in
                  re.findall(r'Overfull \\hbox \(([\d.]+)pt too wide\) in alignment at lines (\d+)--(\d+)',
                             text)]
        name = log.stem
        if not boxes:
            print(f"  overfull boxes        : 0  ({name})")
            continue
        boxes.sort(reverse=True)
        print(f"  overfull boxes        : {len(boxes)}  OVERFLOW  ({name})")
        for pt, a, b in boxes:
            print(f"    {pt:7.1f}pt too wide at lines {a}--{b}")
        worst = 1
    return worst


def probe_tables() -> int:
    pdflatex = shutil.which("pdflatex")
    if pdflatex is None:
        print("  [layout] pdflatex not found"); return 2
    opts = class_options()
    pre = source()
    tabcolsep = re.search(r'\\setlength\{\\tabcolsep\}\{([^}]*)\}', pre)
    tabcolsep = tabcolsep.group(1) if tabcolsep else "6pt"

    lines = [r"\documentclass[%s]{elsarticle}" % opts, r"\usepackage{booktabs}",
             r"\newsavebox{\probebox}", r"\begin{document}",
             r"\setlength{\tabcolsep}{%s}" % tabcolsep,
             r"\typeout{PROBE textwidth \the\textwidth}"]
    for name in TABLES:
        body = (SRC / "tables" / f"{name}.tex").read_text()
        tab = re.search(r'\\begin\{tabular\}.*?\\end\{tabular\}', body, re.S)
        if tab is None:
            print(f"  [layout] no tabular found in {name}.tex"); return 2
        size = r"\small" if r"\small" in body else ""
        lines += [r"\begin{lrbox}{\probebox}" + size + tab.group(0) + r"\end{lrbox}",
                  r"\typeout{PROBE %s \the\wd\probebox}" % name]
    lines += [r"\mbox{}", r"\end{document}"]

    tmp = Path("/tmp/_el_layout_probe.tex")
    tmp.write_text("\n".join(lines))
    out = subprocess.run([pdflatex, "-interaction=nonstopmode",
                          "-output-directory=/tmp", str(tmp)],
                         capture_output=True, text=True).stdout
    got = dict(re.findall(r'PROBE (\S+) ([\d.]+)pt', out))
    if "textwidth" not in got:
        print("  [layout] probe did not compile; cannot measure tables"); return 2

    tw = float(got["textwidth"])
    print(f"  class                 : [{opts}]  tabcolsep {tabcolsep}")
    print(f"  textwidth             : {tw:.1f}pt")
    bad = 0
    for name in TABLES:
        if name not in got:
            print(f"    {name:32} NOT MEASURED"); bad = 1; continue
        w = float(got[name]); slack = tw - w
        if slack < 0:
            print(f"    {name:32} {w:7.1f}pt  OVERFLOWS by {-slack:.1f}pt"); bad = 1
        elif slack < MIN_SLACK_PT:
            print(f"    {name:32} {w:7.1f}pt  slack {slack:.1f}pt  TIGHT (< {MIN_SLACK_PT}pt)"); bad = 1
        else:
            print(f"    {name:32} {w:7.1f}pt  slack {slack:.1f}pt")
    return bad


def main() -> int:
    a = scan_log()
    b = probe_tables()
    if 2 in (a, b):
        return 2
    return 1 if (a or b) else 0


if __name__ == "__main__":
    raise SystemExit(main())
