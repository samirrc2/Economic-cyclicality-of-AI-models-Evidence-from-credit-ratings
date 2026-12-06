#!/usr/bin/env bash
# Build the Economics Letters deliverables and run the EL compliance gate.
#
#   bash EL/tools/build.sh
#
# Writes to EL/out/: manuscript.pdf, supplementary.pdf, title_page.pdf, highlights.pdf,
# cover_letter.pdf.
# Sources stay in EL/src/ -- same split as paper/src and paper/out.
#
# Exits non-zero if the EL caps are breached (2,000 words main text, 100-word abstract,
# 1-7 keywords, <=6 JEL codes, 3-5 highlights of <=85 characters), so a build that
# passes is a submission that fits.
set -euo pipefail

EL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$EL/src"
OUT="$EL/out"
export PATH="$PATH:$HOME/Library/TinyTeX/bin/universal-darwin"
mkdir -p "$OUT"

command -v pdflatex >/dev/null || { echo "[el] pdflatex not found"; exit 2; }
# Interpreter, in order of preference: an explicitly exported PY (what a reproduction
# harness sets, since .venv is gitignored and a fresh clone has none), then this
# repository's own venv, then whatever python3 is on PATH. The last is a fallback that
# may lack scipy/matplotlib/pymupdf; requirements.txt lists what is needed.
PY_BIN="${PY_BIN:-${PY:-$EL/../.venv/bin/python}}"
[ -x "$PY_BIN" ] || PY_BIN="$(command -v python3)"

# EL generates its own tables and figures, into EL/ only. The repository's paper/ is
# never written to: EL is a separate venue with a different headline table, and the earlier
# submission's own artifacts must not move to serve it.
echo "[el] artifacts (observed/warranted/excess, mechanism, capital)"
"$PY_BIN" "$EL/analysis/make_warranted_claims.py" >/dev/null
"$PY_BIN" "$EL/analysis/make_mechanism_claims.py" >/dev/null
"$PY_BIN" "$EL/analysis/make_capital_claims.py"  >/dev/null
echo "[el] tables and figures"
"$PY_BIN" "$EL/analysis/make_el_tables.py"  | sed "s/^/  /"
"$PY_BIN" "$EL/analysis/make_el_figures.py" | sed "s/^/  /"

cd "$SRC"
# Both cite, so both need the bibtex pass; three runs settle the reference list and the
# cross-references. The supplement carries the additional analyses and the prompts,
# which are not an appendix of the manuscript -- see the header of supplementary.tex.
for f in manuscript supplementary; do
  echo "[el] $f"
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >/dev/null
  bibtex "$f" >/dev/null || true
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >/dev/null
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >/dev/null
done

for f in title_page highlights_doc cover_letter; do
  [ -f "$SRC/$f.tex" ] || continue
  echo "[el] $f"
  pdflatex -interaction=nonstopmode -halt-on-error "$f.tex" >/dev/null
done

# Keep only sources in src/: move every generated artefact to out/.
for ext in pdf aux log bbl blg out toc spl; do
  for f in "$SRC"/*."$ext"; do
    [ -e "$f" ] || continue
    case "$f" in *figures*) continue;; esac
    mv -f "$f" "$OUT/"
  done
done
# The figures are inputs, not outputs -- restore anything the sweep caught.
for f in "$OUT"/Figure_*.pdf; do
  [ -e "$f" ] && mv -f "$f" "$SRC/figures/"
done
mv -f "$OUT/highlights_doc.pdf" "$OUT/highlights.pdf" 2>/dev/null || true

echo "[el] editable highlights (EL requires an editable file, not a PDF)"
"$PY_BIN" "$EL/tools/make_highlights_docx.py"

echo "[el] compliance gate"
echo "[el] title consistency (every copy must match the manuscript)"
"$PY_BIN" "$EL/tools/check_title.py"
"$PY_BIN" "$EL/tools/wordcount.py"
echo "[el] number binding"
"$PY_BIN" "$EL/tools/bind_numbers.py"
echo "[el] table cells"
"$PY_BIN" "$EL/tools/check_tables.py"
echo "[el] layout / margins"
"$PY_BIN" "$EL/tools/check_layout.py"
echo "[el] out/ ->"; ls -1 "$OUT"/*.pdf
