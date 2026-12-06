# Economic cyclicality of AI models: Evidence from credit ratings

Reproducibility artifact for the *Economics Letters* (Elsevier) paper of the same title.
The manuscript, its analysis and its gates live in [`EL/`](EL/); everything else in this
repository is the frozen experiment they read.

**Authors:** Samir Chincholikar (Independent researcher) · Robin Chawla (Independent researcher, corresponding author)
**ORCID:** [0009-0007-2779-3492](https://orcid.org/0009-0007-2779-3492) · [0009-0007-2807-3948](https://orcid.org/0009-0007-2807-3948)
**Contact:** robin.chawla.cse14@iitbhu.ac.in · samir.chincholikar@gmail.com
**Repository:** https://github.com/samirrc2/Economic-cyclicality-of-AI-models-Evidence-from-credit-ratings
**Zenodo DOI:** [10.5281/zenodo.21864041](https://doi.org/10.5281/zenodo.21864041)

This repository regenerates every number, table, and figure in the paper from a **frozen
80,590-assessment dataset**, offline and at zero cost. Synthetic firm fundamentals are held
**byte-identical** across an ordered five-point macroeconomic-severity axis (and a matched
placebo axis carrying information irrelevant to credit), so any change in a model's rating
is attributable to the macroeconomic context alone — identification the observational
Amato–Furfine test cannot provide.

## Summary of results

Attribution is not excess: an unchanged balance sheet is genuinely riskier in a recession,
so a measured slope mixes warranted sensitivity with excess. The paper therefore benchmarks
the observed response against **both** rating disciplines, and the seven models satisfy
neither.

- **Every model is cyclically sensitive:** 0.182 to 0.775 rating notches of downgrade per
  severity step under the terse framing, every interval excluding zero. Against an idealised
  **through-the-cycle** benchmark, where the warranted slope is zero by construction, all of
  that movement is excess.
- **Against a structural point-in-time benchmark they move far too little.** Inverting the
  economy-wide default rate each scenario states through the Basel single-factor model gives
  a warranted 1.67 to 1.96 notches per step; observed responses are **11 to 41%** of that,
  every deviation interval excluding zero.
- **Asymmetric:** downgrade sensitivity is ≈ 3.2× upgrade sensitivity, and the ratio exceeds
  one in every model.
- **Robust** to served-model (`system_fingerprint`) fixed effects, a token-log-probability
  estimator, the placebo axis (net 0.387, 95% CI [0.363, 0.412]) and the Amato–Furfine
  ordered probit.
- **"Through-the-cycle" prompting does not fix it:** it anchors the rating while suppressing
  the point-in-time default probability that should still move. Log-odds PD retention runs
  from 0.587 down to −0.106, below the 0.75 threshold in every model — against 0.42 to 0.92
  under a *generic* stability instruction, so the extra suppression tracks instructions that
  name the cycle.
- **It is miscalibration, not lost judgement:** Spearman rank correlation between assigned
  rating and designed credit-quality tier stays near 0.97 across states for six of seven
  models.
- **Capital consequence, by mandate:** required capital on an identical firm rises 1.02 to
  3.50 pp of exposure boom-to-recession (excess under a through-the-cycle mandate), while the
  point-in-time benchmark path requires 5.50 to 6.93 pp — a shortfall of 3.42 to 5.71 pp.

The canonical values behind every figure in the paper live in [`claims.json`](claims.json).

## Reproduce

Reproduction is **offline, deterministic, and free** — it performs no model capture and calls no
vendor API.

```bash
git clone <repository URL>
cd <repository>
python3 -m venv .venv && source .venv/bin/activate   # Python 3.10+ required
pip install -r requirements.txt
bash reproduce.sh              # full: verify inputs + unit tests + regenerate claims.json + SHA match
bash reproduce.sh --quick      # fast (seconds): integrity + unit tests + primary estimands
python -m unittest tests.test_canonicalize -v   # canonicalize serialization only
```

`reproduce.sh` (1) verifies the frozen firm batteries and all 57 capture CSVs against their recorded
SHA-256 receipts, (2) verifies the pre-registration freeze, (3) regenerates `claims.json` and requires
a **byte-identical** SHA-256 match to the committed file, and (4) regenerates the seven revision
artifacts — `claims_revision.json`, `reviewer_revision.json`, `real_arm.json`, `ofat.json`,
`seeds_epochs.json`, `joint_spec.json`, `synthetic_real_overlap.json` — and byte-compares each. Floats are integer-quantized to
12 decimal places before write (`analysis/canonicalize.py`), so the hash is stable across platforms.

Optional pinned image (same check):

```bash
docker build -t p5-repro -f environment/Dockerfile . && docker run --rm p5-repro
```

The committed results regenerate byte-for-byte under Python 3.11.5 with numpy 2.4.6, scipy 1.17.1, pydantic 2.13.4, PyYAML 6.0.3, matplotlib 3.11.2 and pymupdf 1.28.2 (recorded in `results/environment.json`; `reproduce.sh` re-verifies the reproduction on every run). `requirements.txt` sets minimums, not pins, so a newer set may also work; Python 3.10 is a hard floor because the config schema uses PEP 604 annotations.

> Live capture (which requires third-party API keys and does cost money) is **not** part of
> reproduction and is documented separately in [`docs/RUNBOOK.md`](docs/RUNBOOK.md).

## Design

The unit of analysis is a *rating cell* = (model, prompt framing, seed, firm, macro state).
`capture/build_firms.py` mints 80 synthetic firms with fixed fundamentals, stratified across five
credit-quality tiers and eight sectors. The orchestrator serialises each firm's fundamentals **once**
and reuses them byte-identically under every macro state, prepending only a number-carried, date-free
macro block (or a matched credit-irrelevant placebo block). The per-cell random seed omits the macro
state, so a firm receives an identical seed across all states — the macroeconomic context is the sole
difference. Each model returns a letter rating (mapped to an S&P notch) and a one-year default
probability. Analysis computes the within-firm notch slope on macro severity (the cyclicality
coefficient), the boom-to-recession swing, the downside/upside asymmetry, the Amato–Furfine
ordered probit, the OpenAI log-probability expected-notch estimator, the placebo-adjusted (net)
coefficient, and the instruction contrasts — all with a firm-clustered, tier-stratified bootstrap.
Full detail in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Data availability (Economics Letters / Elsevier)

EL applies Elsevier's research-data **Option C**: deposit the data in a repository, and cite
and link it from the article. This artifact uses **Zenodo** as the citable archive; GitHub is
the working copy.

| | |
|--|--|
| Working copy | GitHub repository (URL above) |
| Archive to cite | **Zenodo** — [10.5281/zenodo.21864041](https://doi.org/10.5281/zenodo.21864041) (concept DOI — always resolves to the newest version; do not replace it with a per-version DOI) |
| Statement text | [`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md) |
| Zenodo metadata | [`.zenodo.json`](.zenodo.json) |
| Citation file | [`CITATION.cff`](CITATION.cff) |

**Deposit contents:** synthetic and real firm batteries, 80,590 frozen assessments, analysis code,
`claims.json` and `claims_revision.json`,
pre-registration. License: MIT (code) + CC-BY-4.0 (data/text).

## Manuscript

The submission lives in [`EL/`](EL/) and is self-contained: it reads this repository's frozen
captures and `claims_revision.json` read-only and writes nothing outside its own folder.

| File | Role |
|------|------|
| [`EL/src/manuscript.tex`](EL/src/manuscript.tex) | Elsevier `elsarticle` letter (source) |
| [`EL/out/manuscript.pdf`](EL/out/manuscript.pdf) | Typeset reading PDF |
| [`EL/src/supplementary.tex`](EL/src/supplementary.tex) | Supplementary material: the additional analyses and the experimental prompts. A separate document rather than an appendix, because EL's 2,000-word cap excludes references and nothing else |
| [`EL/out/supplementary.pdf`](EL/out/supplementary.pdf) | Typeset supplement |
| [`EL/out/highlights.docx`](EL/out/highlights.docx) | Highlights, the editable file EL requires |
| [`EL/out/title_page.pdf`](EL/out/title_page.pdf) | Separate title page |
| [`EL/src/refs.bib`](EL/src/refs.bib) | bibliography |
| [`EL/submission/`](EL/submission/) | exactly the files to upload, with `UPLOAD_THESE.md` |
| [`EL/README.md`](EL/README.md) | compliance, gates, layout and open items |

**Before submitting:** `bash EL/tools/build.sh` rebuilds every deliverable and runs all four
gates (word and format caps, number binding, table re-derivation, margins), then
`python EL/tools/make_submission.py` assembles `EL/submission/`. The build exits non-zero if
any gate fails.

There is **no anonymised manuscript and no tracked-changes copy**. EL runs a *single*
anonymized review, so there is nothing to blind; and at the earlier submission a tracked
copy uploaded beside the clean one became the editor's reading copy.

## Repository layout

```
reproduce.sh                 one-command offline reproduction + integrity check
claims.json                  canonical results — every cited estimand and 95% CI
requirements.txt             dependencies (exact versions pinned in environment/)
environment/Dockerfile       pinned image for a byte-identical run

config/                      schema + models.yaml, grid.yaml, firms.yaml, loader
capture/                     live-capture pipeline (build_firms, agent, orchestrator, ledger, freeze)
analysis/                    ratings, cyclicality, probit, stats, capital, run.py -> claims.json
  make_tables.py             claims.json -> results/tables (CSV + LaTeX)
pilot/                       verdict.py -> PILOT_VERDICT.md

data/
  firms/                     frozen synthetic firm battery (+ manifest, SHA-256)
  raw/                       frozen model-output captures (80,590 retained assessments)
  frozen/                    per-capture SHA-256 freeze receipts
manifest/                    config hash, firm fingerprints, probe receipts, ledgers
results/                     regenerable outputs (tables, reviewer diagnostics)
EL/                          the Economics Letters submission, self-contained
  src/                       manuscript sources — .tex, .bib, tables, figures
  out/                       generated deliverables — PDFs and the highlights .docx
  submission/                exactly the files to upload (UPLOAD_THESE.md lists them)
  analysis/                  the benchmark, mechanism and capital estimands -> EL/results/
  results/                   warranted.json, mechanism.json, capital_v2.json
  tools/                     build.sh and the four gates
  notes/                     compliance audit, word budget, revision plan

PREREGISTRATION.md           frozen day-1 contract (estimands, battery, gate, stopping rules)
PREREGISTRATION.freeze.txt   SHA-256 freeze of the contract
PREREGISTRATION_AMENDMENTS.md post-freeze changes (8 amendments: v_stable arm, Grok drop,
                             title, frontier probe + grids, OFAT decomposition, real-fundamentals
                             and replication-stability arms, configuration hash). The benchmark,
                             rationale and two-mandate capital analyses added for EL are
                             post-hoc and are labelled as such in the manuscript.
docs/                        ARCHITECTURE · RUNBOOK · DECISIONS · REVIEW_DIAGNOSTICS
```

## Provenance and integrity

- **Pre-registered.** `PREREGISTRATION.md` is SHA-256-frozen (`PREREGISTRATION.freeze.txt`) and
  re-verified by `reproduce.sh`; every post-freeze change is logged in `PREREGISTRATION_AMENDMENTS.md`.
- **Frozen and hashed.** Every capture CSV carries a SHA-256 freeze receipt; the analysis reads only
  frozen CSVs and is a pure, seeded function of them.
- **Capture-level error gate.** `capture/freeze.py` refuses to freeze any capture whose error rate
  exceeds the 2% threshold set in `PREREGISTRATION.md` §5. It rejects a whole file and has no
  mechanism for discarding individual rows, so four captures were excluded entirely rather than
  trimmed. Three were extra-seed captures, which is why three models carry two replicates per cell
  rather than five; the fourth was a real-firm GPT-6 Astra through-the-cycle run that feeds no
  reported result. All four are listed with error rates and causes in
  `results/revision_extras.json`.
- **No secrets.** API keys are never stored in the repository; live capture reads them from a
  location outside the tree.

## How to cite

Please cite both the paper and this artifact. Machine-readable metadata is in
[`CITATION.cff`](CITATION.cff); the citable Zenodo DOI is
[10.5281/zenodo.21864041](https://doi.org/10.5281/zenodo.21864041), also recorded in
[`DATA_AVAILABILITY.md`](DATA_AVAILABILITY.md) and in the manuscript's reference list.

## License

Code is released under the MIT License; data, analysis outputs, and text under CC-BY-4.0. See
[`LICENSE`](LICENSE).
