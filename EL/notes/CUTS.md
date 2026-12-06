# Word budget: 3,816 → 2,000 (EL)

> **Superseded by the post-review rewrite.** The budget below describes the FIRST
> cut, made from the pre-rejection manuscript. The current EL manuscript is cut from the
> rebuilt paper instead and lands at **1,751 words**. What carries over is the method —
> measure per section, cut restatement before evidence, and never cut a referee answer —
> and the record of which quantities were moved to the appendix.

Measured with `EL/tools/wordcount.py`, which inherits the earlier counting convention
(texcount on a stripped copy, plus 3.5 words per citation command, because texcount
scores `\citep{...}` as zero but it renders as "(Author et al., 2024)").

## Where the 2,500 was

Per-section measurement of `paper/src/manuscript.tex` at the earlier submitted state
(2,499 main-text words against the earlier 2,500 cap — one word of margin):

| Section | Earlier | EL target |
|---|---|---|
| 1. Introduction | 485 | 450 (absorbs §2) |
| 2. Related literature | 248 | — folded in |
| 3. Design and identification | 513 | 370 |
| 4.1 LLMs are procyclical | 249 | 200 |
| 4.2 The procyclicality is asymmetric | 88 | 85 |
| 4.3 TTC instructions anchor | 338 | 260 |
| 4.4 Capital consequences | 176 | 150 |
| 5. Conclusion | 343 | 230 |

## What was actually cut

**No claim, number, interval, caveat or citation was dropped.** Every figure in the EL
manuscript is carried over verbatim from the earlier version, which binds to `claims.json`.
Nothing in `EL/` recomputes anything.

1. **"Related literature" folded into the Introduction** (−248 as a section). This is the
   single largest structural saving and the standard letter-format move: EL letters run
   4–8 pages and rarely carry a separate literature section. All 11 citations from the
   deleted section survive in the Introduction's second paragraph.

2. **Three-contribution itemisation compressed** (−~25). "We make three contributions.
   First… Second… Third…" → "Three results follow." plus the same three sentences without
   the enumerators.

3. **Restated conclusions deleted, not softened** (−~45):
   - §4.1's closing "Magnitude is therefore a model-selection variable; the claims we press
     are the structural ones…" — the preceding sentence already says capability buys a lower
     level and not a different character, and §4.3 makes the point with evidence.
   - §4.1's "Its structure matters more than its width." — the next three sentences are that
     argument.
   - The Conclusion's "Neither frontier model differs significantly from a Flash-tier model"
     — stated in the abstract, the introduction and §4.1; the prudential inference it
     supports is kept.
   - The Conclusion's "and they do so most completely where capability is highest" — §4.3
     establishes it and the following clause restates it vividly.

4. **Design-section detail thinned, not removed** (−~20). The per-model seed-count
   bookkeeping and the dated-snapshot/alias distinction already appear in full in
   Appendix A; the main text now states the fact and cites the appendix. The
   temperature-zero justification, the frontier-model caveats and the `gemini-pro`
   reproduction at temperature zero all stay in the main text, because they answer
   referee objections directly.

5. **Two adverbial phrases** (−~14): "a common set of indicators including", "and isolates
   the macro axis as the treatment contrast".

6. **Also cut as EL-ineligible:** the earlier `\printcredits` block (CRediT moves to the title
   page), and the `\begin{highlights}` environment (EL wants highlights as a separate
   upload, so they live in `src/highlights.tex` and render to `out/highlights.pdf`).

## Result (first cut — superseded)

```
EL main text : 1987   cap 2000 -> under by 13
abstract     :   96   cap  100 -> under by  4
keywords     :    6   allowed 1-7
JEL codes    :    6   cap    6
highlights   :    5   allowed 3-5; longest 78 of 85 chars
```

**The 13-word margin is thin.** Any added sentence breaks the cap, so re-run
`python3 EL/tools/wordcount.py` after every edit — `tools/build.sh` does it automatically
and exits non-zero on a breach, alongside the three other gates (see README, "Gates").
If more room is wanted, the next cheapest cuts in
descending order are: the Cantor (1996) market-pricing clause in the Introduction (−12),
§4.4's rhetorical opener "What matters is not that the rating moves but what the movement
costs" (−13), and §4.3's "At first sight that suggests through-the-cycle prompting reduces
procyclicality. It does not." (−13). All three are rhetoric rather than evidence, which is
why they were kept while evidence was not cut.

## The strict reading

EL says 2,000 words "excluding references" and names no other exclusion. On the harshest
possible reading — counting front matter, captions, declarations and both appendices, and
excluding only the reference list — the manuscript is **2,830 words**. `wordcount.py`
prints this figure on every run but does not gate on it, because:

- EL's own published letters carry appendices and online supplements beyond 2,000 words;
- the cap is worded "usually limited to", i.e. editorial rather than mechanical;
- gating the strict figure would require deleting Appendix A, which exists to answer the
  earlier referees and is the paper's robustness evidence.

If a desk editor applies the strict reading, the fallback is to move Appendices A and B out
of the manuscript and submit them as supplementary material — EL explicitly invites
supplementary files — which drops the strict figure to roughly the main-text figure. This
is a formatting change, not a content change, and should be made only if asked.

## What the cut did *not* touch

The tables. All four are byte-identical copies of `paper/src/tables/`, gated by
`tools/check_assets.py`, because that identity is what lets `paper/tools/verify_tables.py`
keep covering them here. When they overflowed the narrower `elsarticle` text block, the
fix was the document class, not the tables — see README, "Layout: why `3p,10pt` and not
`preprint`". If a table ever has to change for EL, change `paper/src/` first, re-run
`verify_tables.py` there, then re-copy.

## Second cut: the post-review manuscript (current)

The rebuilt paper is 3,816 main-text words, so this cut removes ~2,100 rather than ~500.
What survives is everything that answers the decision letter:

- the warranted benchmark and the observed / warranted / excess comparison (R1);
- the rationale and discrimination evidence, which is what makes the anchoring claim
  stand without the verbalised PDs (R3a, R3b);
- the two-mandate capital section (R4).

What went to the appendix or the archive: the arms-framework table, the asymmetry
subsection (compressed to two sentences in §3.1), the macro-factor decomposition, the
real-fundamentals detail, and the long methodological hedges. The literature is folded
into the introduction, as in the first cut.

Result: **1,751 words, 249 under the cap** — enough margin to answer a desk query without
another cut.
