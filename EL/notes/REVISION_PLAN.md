# Revision plan — addressing the earlier review

> **STATUS (5 Dec 2026): implemented, except R2.** R1 was run and its result is decisive —
> all seven models are significantly *under*-responsive against the point-in-time
> benchmark, so the reframing below was adopted and the manuscript rebuilt around it.
> Every analysis item is complete and every presentation item is applied; all gates
> pass (130/130 numbers bound, 285/285 table cells re-derived, 55/55 locators resolve).
> **R2 is not done** — it needs published agency transition matrices that are not in this
> repository and could not be obtained offline. **R3c is not done** — the Ollama runtime
> is not installed, though the model is downloaded.
>
> Two consequences worth reading before planning the submission:
> the paper is now **3,816 main-text words** and no longer fits any letters format, and
> **`EL/` is superseded** — see the banner on its build and its README.

The decision letter raised seven distinct objections. They are not equally serious: three
are presentation, one is a submission-process error that cost us the read, and three go at
the substance. One of the substantive three is, on inspection, worse than the editor knew.

> The manuscript requires substantial improvement in its presentation and organization. The
> formatting is inconsistent, several tables and figures are incomplete or poorly presented,
> and the extensive revision marks make the paper very difficult to read. Beyond these
> issues, the additional experiments are not well integrated into a coherent research
> framework. I also remain concerned that the analysis does not clearly distinguish
> legitimate macroeconomic sensitivity from excessive rating procyclicality. The
> interpretation of the through-the-cycle prompting results and the regulatory capital
> implications is not sufficiently convincing.

---

## 0. Read this first: the identification objection inverts the headline

The editor's middle objection — *"does not clearly distinguish legitimate macroeconomic
sensitivity from excessive rating procyclicality"* — is correct, and the paper has no
answer to it as written.

**The gap.** Holding fundamentals byte-identical establishes *attribution*: the rating moved
because of the macro block and not because credit quality changed. The paper treats that as
establishing *illegitimacy* — "procyclicality by construction". It does not. An identical
balance sheet genuinely carries a higher one-year default probability in a recession; a
point-in-time rating is *supposed* to move. The measured slope conflates warranted
point-in-time sensitivity with excess. The placebo does not close this: it nets out generic
context-responsiveness (weather, traffic), not warranted macroeconomic responsiveness, so
the net 0.387 still contains whatever movement is justified.

**How bad.** `paper/reviews/warranted_slope_probe.py` builds the missing benchmark from the
instrument itself. Each macro block states an economy-wide default rate — 0.6, 1.4, 2.3,
4.1, 7.5 per cent, a **12.5× swing**. Inverting those through the Basel ASRF model (the same
framework the paper already uses for capital) gives the systematic factor in each state, and
pushing a firm's through-the-cycle PD through the conditional-PD formula gives the warranted
notch path.

| | notches per severity step |
|---|---|
| Warranted (PIT), across 8 calibrations × 4 credit tiers | **0.78 – 2.23** |
| Observed, all seven models, terse framing | **0.182 – 0.775** |

Every model sits at or below the bottom of the warranted range. **Against a point-in-time
benchmark the finding is under-reaction, not excessive procyclicality.** The sign of the
paper's headline flips.

These are feasibility numbers, not results — crude ladder, free long-run-PD parameter, no
bootstrap — but the conclusion is robust to every calibration tried, because it is driven by
the 12.5× default-rate swing the prompt itself states.

**What survives.** The "procyclicality" reading is valid only against a *through-the-cycle*
benchmark, where warranted β = 0 by construction. That is the right benchmark for a rating
agency, which claims TTC — but it has to be argued, not assumed, and the paper currently
assumes it.

**The stronger paper this points to.** The models are not TTC raters (β ≠ 0, significantly,
in all seven) and they are not competent PIT raters either (β far below warranted). They
also cannot be instructed into either mode: the TTC prompt flattens the rating *and* kills
the PD sensitivity that should remain. The defensible contribution is not "LLMs are
procyclical" but:

> **LLM credit assessments are neither through-the-cycle nor point-in-time. They move the
> rating enough to violate TTC discipline while moving it far too little to be a valid PIT
> assessment, and prompt framing shifts the blend without ever reaching either pole.**

That claim is robust to the benchmark problem rather than destroyed by it, it subsumes the
existing results rather than discarding them, and it is a sharper prudential warning: a
supervisor can price a known PIT rater or a known TTC rater, but not an unprincipled blend
that moves with wording.

**Decide this before writing anything.** Every other item below is scoped by it.

---

## Cost constraint: no new API spend

**$254.57 is already sunk** across 99,366 captured rows. The plan below adds **zero API
calls.** That is not a compromise — the blocking item was always free, and the two
objections that looked like they needed new captures turn out to be better answered from
data already on disk than from anything new money would buy.

| Item | New API spend |
|---|---|
| R1 warranted benchmark · R2 agency benchmark · R4 capital · R5–R7 | **$0** — re-analysis and writing |
| R3a rationale analysis · R3b discrimination | **$0** — fields already captured, never used |
| R3c open-weights arm | **$0 API** — `llama3.1:8b` is already downloaded locally |
| M1–M10, all presentation | **$0** |

`reproduce.sh` is already offline and free by design, so R7 costs nothing either.

## A. Research changes

### R1 — Build the warranted-sensitivity benchmark *(blocking; $0)*
Pure re-analysis of the frozen captures plus a closed-form Basel calculation. Promote
`warranted_slope_probe.py` to a real estimand in `analysis/`.
- Calibrate the notch↔PD ladder against published agency one-year default rates by rating
  rather than the current "loosely calibrated" anchors.
- Invert the five stated default rates for the systematic factor; report the implied path
  and sanity-check it against 2009 and 2020 so a referee can see the severe state is
  extreme but not absurd.
- Report **three** numbers per model — observed β, warranted-PIT β, excess = β − β_warranted
  — each with the existing firm-clustered bootstrap.
- Report the TTC benchmark too (warranted β = 0), so both readings are explicit.
- Sensitivity on asset correlation, long-run PD and ladder anchors; the 259-cell grid
  machinery extends directly.

### R2 — Add an empirical benchmark beside the structural one *($0 API; needs data access)*
ASRF is a model and a referee can reject the model. Regress realised agency notch migrations
on a macro-severity index built from the same five indicators, using published annual
transition matrices. No API calls — the cost is obtaining the S&P/Moody's default studies,
which are generally available as free annual PDFs. If the structural and empirical benchmarks
bracket the observed slopes consistently, the result is close to unassailable.

### R3 — Rescue the TTC interpretation *without* the verbalised PD *($0)*
The editor finds this unconvincing because for five of seven models it rests on elicited PDs
the paper itself disclaims. New captures were the obvious fix. They are not the best one:
**95,617 captured rationales have never been analysed**, and they answer the objection more
directly.

**R3a — Rationale analysis.** A scan of the existing free text already shows the mechanism:

| framing | TTC vocabulary | macro still cited |
|---|---|---|
| point-in-time | 0.0% | 72–100% |
| terse | 0.0% | 61–100% |
| "be stable" | 0.4–2.7% | 54–93% |
| **through-the-cycle** | **27–32%** | **78–93%** |

Under the TTC instruction the models visibly receive and adopt the instruction (0% → ~30%
TTC vocabulary) and keep citing macroeconomic conditions as a driver (78–93%) — while the
rating slope flattens and PD retention collapses below threshold in all seven. The signal is
still being ingested; only the output stops moving. **That is the anchoring claim, evidenced
without reference to any stated probability.** It is strictly stronger than what a new
elicitation arm would have bought, because it needs no calibration assumption at all.

Also note the macro-mention rate is **U-shaped in severity** in every framing — lowest at
neutral, rising toward both extremes — and the TTC instruction *compresses* that variation
(38pp range under terse → 15pp under TTC). A second free mechanism result.

Build this properly: pre-register the keyword lexicons, report per-model rather than pooled,
hand-validate a stratified sample of a few hundred rationales for classification accuracy,
and report the macro-mention and TTC-adoption gradients with the same clustered bootstrap as
every other estimand.

**R3b — Discrimination from the existing cross-section.** Does the model still rank credit
quality correctly under stress? Compute rank correlation between assigned notch and the
firm's credit-quality tier, within each macro state, per model. If discrimination holds while
the level shifts, the models are re-anchoring the scale rather than losing the signal — a
cleaner mechanism statement than the PD slope, and computable entirely from captured ratings.

**R3c — Open-weights arm *(optional; $0 API, local compute only)*.** `llama3.1:8b` is
already downloaded under `~/.ollama`; only the runtime needs reinstalling. It exposes token
log-probabilities unconditionally, so it extends the log-prob corroboration beyond the three
OpenAI arms. Gemini's API does not expose log-probabilities at all, so no amount of new
spend would have closed that gap — a local model is the only route, and it is free.

**Dropped:** the definitions-supplied arm and the new pairwise-elicitation arm. Both need
new captures, and R3a answers the objection better.

### R4 — Rebuild the capital section on a defensible convention *($0)*
The paper maps what is effectively a PIT rating straight into the IRB formula, whose PD
inputs are meant to be long-run averages. Pure re-analysis:
- State the convention explicitly and compute under both rating-as-PIT and rating-as-TTC.
- Report the capital consequence of the **excess** slope from R1, not the raw slope.
- Reframe from a magnitude to an exposure: a channel through which a model-driven pipeline
  transmits the cycle into capital, direction robust, magnitude assumption-dependent.
- Drop or heavily qualify "nearly twice that for the most sensitive model", which reads as a
  forecast.

### R5 — Reorganise the added arms into one framework *($0; answers "not well integrated")*
Re-present the arms as a single estimand plus the threats to it:

| Threat to the excess-procyclicality estimate | Arm |
|---|---|
| Firms are not real | real SEC-filer fundamentals |
| The model reacts to *any* context | credit-irrelevant placebo |
| Which macro channel drives it is unknown | OFAT decomposition |
| It is sampling noise | replicate seeds, cross-epoch drift |
| It is an artefact of weak models | frontier arms, pairwise model tests |
| It is an artefact of the elicitation | log-prob estimator, R3a rationales, R3b ranking |

One table, one sentence each, in the design section rather than scattered through results.

### R6 — Rescope *($0)*
With R1 in, the capability story becomes a secondary result. One paragraph, not a headline.

### R7 — Re-run and re-freeze *($0)*
No new captures means no new SHA receipts and no error-gate pass. `reproduce.sh` is offline
and free; `claims.json` regenerates; `bind_manuscript_numbers.py` and `verify_tables.py`
stay green. Add a `PREREGISTRATION_AMENDMENTS.md` entry for each new *analysis* (R1, R2,
R3a, R3b), flagged explicitly as post-hoc rather than pre-registered — the rationale and
ranking analyses are exploratory re-use of frozen data and must be labelled as such.

## B. Manuscript and presentation changes

### M1 — Submit the clean manuscript only *(highest value per minute of work)*
The cover letter said "A tracked-changes copy is included", and the editor read it:
`paper/out/manuscript_tracked.pdf` is 15 pages of dotted-underline markup that breaks words
mid-line. *"The extensive revision marks make the paper very difficult to read"* is a
description of that file. For a fresh submission there is no revision to track — submit the
clean PDF and nothing else. This objection disappears entirely and costs nothing.

### M2 — Fill every blank table cell
This is what "incomplete tables" means. Currently **11 blank cells in Table 1** and **8 in
the robustness table**. Put an explicit em-dash in each and a one-line note saying why
("— : provider does not return rating-token log-probabilities"; "— : model not in the
real-fundamentals arm"). A reader cannot distinguish "not measured" from "measured as zero"
from "we forgot".

### M3 — Split Table 1 into two tables
Panels A and B share one eight-column spec. Panel A's "Resid. (95% CI)" is far wider than
anything in Panel B, which leaves a conspicuous gap between "Spread" and "Default" and an
entirely empty trailing column on every Panel B row. Two tables, each with its own column
spec, removes both artefacts. This is almost certainly part of "poorly presented".

### M4 — Move Figure 2's title out of the image
Figure 2 carries a full-sentence title inside the artwork ("Asymmetry with 95% firm-clustered
bootstrap CIs: every model downgrades faster than it upgrades"), duplicating the caption.
Elsevier's artwork rules state the caption title must not be displayed on the figure itself.
Delete it in `analysis/make_figures.py`.

### M5 — Regenerate Figure_2.pdf *(font defect, verified)*
`Figure_2.pdf` embeds a **Type 3** font; `Figure_1.pdf` embeds TrueType. Elsevier requires
vector artwork with the font embedded. The committed file is stale: `make_figures.py` already
sets `pdf.fonttype: 42` ("embed TrueType (no Type-3)"), and regenerating produces Type0 for
both. One command. Affects the EL copy too — re-copy afterwards so `EL/tools/check_assets.py`
stays green.

### M6 — Move table notes below the table body
Elsevier: "place any table notes below the table body". Table 1's dagger note and its column
definitions currently live inside the caption, which is why that caption runs to eleven lines
and reads as a wall of text. Splitting caption (what the table shows) from notes (how to read
it) is a large, cheap legibility gain and goes directly at "poorly presented".

### M7 — Reinstate a literature section
It was folded into the introduction for the EL word limit. If the target is full-length, bring
it back — the editor's "coherent research framework" complaint is partly that the paper does
not situate its benchmark choice in the TTC literature, which is exactly what R1 now needs.

### M8 — Rewrite the abstract and introduction around the R1 framing
If the "neither TTC nor PIT" reframing is adopted, these are rewrites, not edits. State the
benchmark problem in the introduction *before* claiming identification — pre-empting the
objection is far stronger than being caught by it twice.

### M9 — Audit formatting consistency end to end
"Formatting is inconsistent" is unspecific, so sweep for it: decimal places within a column,
notation for negative numbers, CI delimiters and spacing, model-name spelling (`GPT-4o` vs
`gpt-4o` vs `\texttt{gpt-4o}`), "through-the-cycle" vs "TTC" vs "through the cycle", British
vs American spelling, and whether tables are referenced as "Table 1" or "Tab. 1". Add a
checker to `paper/tools/` so it stays fixed.

### M10 — Fix the appendix float numbering in the earlier source too
EL requires appendix floats numbered separately (Table A.1, A.2); this was fixed in `EL/` but
`paper/` still numbers them in the main-text sequence. Worth aligning either way.

---

## C. Submission-process changes

- **S1.** Submit clean only; never upload a tracked copy as the reading file (see M1). If a
  journal wants one, upload it as a clearly labelled supplementary item.
- **S2.** Before submitting, read the compiled PDF end to end as a reader would. Every one of
  M2–M6 is visible on sight and none of them was caught.
- **S3.** Corresponding-author contact details: EL's checklist requires a full postal address
  and phone number, which the title page lacks. Same gap would apply at most Elsevier titles.

---

## Sequencing

1. **Decide the framing** (section 0). Nothing else is worth starting first.
2. **R1**, then **R2** — the benchmark determines what the paper claims.
3. **R3** and **R4** — these two objections largely dissolve once R1 fixes the yardstick.
4. **R5**, **R6**, **R7** — reorganise, scope, re-freeze.
5. **M1–M6** — mechanical, a day's work, and together they answer the entire first half of
   the rejection.
6. **M7–M10**, then **C**.

M1–M6 are cheap and should be done regardless of venue or framing.

---

## Venue note

These changes pull in opposite directions from the current EL plan. The editor's objections
are answered by *adding* content — a benchmark, a second benchmark, a new elicitation arm, a
rebuilt capital section — while `EL/` is cut to a 2,000-word cap with 13 words of margin.
Three options:

- **EL with a heavy appendix.** Main text carries the reframed claim and the excess-slope
  table; everything else goes to appendices and the Zenodo archive. Viable, but EL is
  accept-or-reject with no revision round, so it is one shot at a paper whose core framing
  has just changed.
- **Return to the earlier target with a genuinely new paper.** The rejection was not "never"; it was a
  presentation failure plus an identification gap. A resubmission that leads with the
  benchmark and the "neither TTC nor PIT" result is a different paper, and the editor saw
  the underlying work as "timely and relevant".
- **A longer-format journal** that can carry the benchmark properly — the natural home if R1
  and R2 both land.

Recommendation: do R1 first and let the result choose the venue. If excess procyclicality is
large and robust under both benchmarks, that is a full-length paper, not a letter.

None of this changes the cost position: every item above is $0 in new API spend, and the
$254.57 already spent is sunk whichever venue is chosen.
