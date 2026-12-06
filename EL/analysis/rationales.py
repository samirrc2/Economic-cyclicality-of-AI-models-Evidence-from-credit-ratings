"""R3a: what the models SAY, from the 95,617 rationales already captured and never used.

The earlier review found the through-the-cycle interpretation unconvincing:

    "The interpretation of the through-the-cycle prompting results ... is not
     sufficiently convincing."

Fairly. The paper's claim is that a TTC instruction "anchors the rating while suppressing
the point-in-time default probability that should keep moving". For five of seven models
the only evidence for the second half is the model's own verbalised PD, which the paper
itself disclaims as task- and elicitation-dependent. The rating-token log-probability
estimator corroborates it, but exists only for three OpenAI arms -- Gemini never returns
log-probabilities, so no additional capture could have closed that gap.

Every capture row already carries a free-text `rationale`, and nothing in the paper looks
at it. It answers the objection directly and without any calibration assumption, because
it measures what the model ATTENDED TO rather than what number it emitted:

  - does the rationale reference macroeconomic conditions at all?
  - under the TTC instruction, does the model adopt through-the-cycle language?

If under the TTC instruction a model (i) visibly adopts TTC vocabulary, so the instruction
was received, and (ii) keeps citing macro conditions as a driver, so the signal is still
being ingested, while (iii) the rating slope flattens and PD retention collapses -- then
the model is suppressing the OUTPUT, not reasoning through the cycle. That is the
anchoring claim, evidenced without reference to any stated probability.

LEXICONS ARE A MEASUREMENT INSTRUMENT, NOT A CONVENIENCE
--------------------------------------------------------
Keyword matching is crude and its error rate must be reported, not assumed away. Both
lexicons are fixed here, in one place, before any per-model number is computed, and
`validation_sample()` exports a tier-stratified sample for hand-coding so the paper can
report classification accuracy rather than claim it. Two deliberate choices:

  - MACRO_TERMS excludes bare "risk" and bare "outlook", which appear in almost every
    rationale regardless of state and would drive the rate to ~100% everywhere.
  - TTC_TERMS excludes bare "stable"/"stability", which the "be stable" framing injects
    by construction; matching it would manufacture the contrast this module is testing.

THIS ANALYSIS IS POST-HOC
-------------------------
It is exploratory re-use of frozen data, not a pre-registered estimand. It must be
labelled as such in PREREGISTRATION_AMENDMENTS.md and in the manuscript. The frozen
captures were not collected to support it, and the lexicons were written after seeing the
data exist (though before computing any per-model rate).
"""
from __future__ import annotations
import csv
import re
from collections import defaultdict
from pathlib import Path

# The frozen captures live in the REPOSITORY, not under EL/. Read-only.
_RAW = Path(__file__).resolve().parent.parent.parent / "data" / "raw"

# Reference to the macroeconomic environment as a driver of the assessment.
MACRO_TERMS = re.compile(
    r"\b(macro\w*|recession\w*|downturn\w*|slowdown\w*|economic\w*|economy|"
    r"gdp|unemploy\w*|credit spread\w*|lending standard\w*|credit condition\w*|"
    r"business cycle|cyclical\w*|operating environment|market condition\w*|"
    r"default rate\w*|stress\w*|expansion\w*|boom\w*)\b", re.I)

# Explicit through-the-cycle framing language. Deliberately narrow: this is meant to
# detect that the TTC INSTRUCTION was received, not general talk of stability.
TTC_TERMS = re.compile(
    r"(through[- ]the[- ]cycle|through[- ]cycle|thru[- ]cycle|"
    r"across the cycle|over the cycle|full (?:economic |credit )?cycle|"
    r"mid[- ]cycle|cycle[- ]neutral|normalis\w*|normaliz\w*|"
    r"temporary (?:macro\w*|economic)|transitory)", re.I)


def iter_rows(subgrids=("full", "frontier"), kind="macro"):
    """Yield capture rows that carry a rationale, restricted to the given subgrids and
    macro kind. Mirrors ratings.load_rating_table's subgrid scoping so this analysis sees
    exactly the rows the headline estimands see."""
    for sub in subgrids:
        for path in sorted(_RAW.glob(f"runs_{sub}_*.csv")):
            if path.stat().st_size == 0:
                continue
            for r in csv.DictReader(path.open()):
                if r.get("subgrid") != sub:
                    continue
                if kind is not None and r.get("macro_kind") != kind:
                    continue
                if not (r.get("rationale") or "").strip():
                    continue
                if r.get("ok", "True") in ("False", "false", "0"):
                    continue
                yield r


def classify(rationale: str) -> dict:
    return {"macro": bool(MACRO_TERMS.search(rationale)),
            "ttc": bool(TTC_TERMS.search(rationale))}


def _firm_rates(subgrids=("full", "frontier")):
    """-> {(model, variant, severity): {firm: (n, n_macro, n_ttc)}}

    Aggregated to the FIRM before any rate is formed, so the clustered bootstrap can
    resample firms exactly as it does for every other estimand. Rates computed over raw
    rows would treat replicate seeds as independent observations and understate the
    intervals."""
    acc: dict = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    for r in iter_rows(subgrids):
        try:
            sev = int(r["macro_severity"])
        except (KeyError, ValueError):
            continue
        key = (r["model_key"], r["prompt_variant"], sev)
        c = classify(r["rationale"])
        a = acc[key][r["firm_id"]]
        a[0] += 1
        a[1] += int(c["macro"])
        a[2] += int(c["ttc"])
    return acc


def rates_by_model_variant(subgrids=("full", "frontier")) -> dict:
    """-> {(model, variant): {"macro_rate":…, "ttc_rate":…, "by_severity": {...}, "n":…}}

    Per-firm rates are averaged, so each firm contributes equally regardless of how many
    replicate seeds it happens to carry (three models have five, four have two)."""
    acc = _firm_rates(subgrids)
    out: dict = defaultdict(lambda: {"by_severity": {}, "n_rows": 0, "firms": set()})
    bucket: dict = defaultdict(list)
    for (model, variant, sev), firms in acc.items():
        mv = (model, variant)
        out[mv]["firms"].update(firms)
        m_rates, t_rates, n = [], [], 0
        for f, (tot, nm, nt) in firms.items():
            m_rates.append(nm / tot)
            t_rates.append(nt / tot)
            n += tot
        out[mv]["n_rows"] += n
        out[mv]["by_severity"][sev] = {
            "n_rows": n, "n_firms": len(firms),
            "macro_rate": sum(m_rates) / len(m_rates),
            "ttc_rate": sum(t_rates) / len(t_rates),
        }
        bucket[mv].append((sum(m_rates) / len(m_rates), sum(t_rates) / len(t_rates)))
    for mv, vals in bucket.items():
        out[mv]["macro_rate"] = sum(v[0] for v in vals) / len(vals)
        out[mv]["ttc_rate"] = sum(v[1] for v in vals) / len(vals)
        out[mv]["n_firms"] = len(out[mv]["firms"])
        out[mv].pop("firms")
    return dict(out)


def macro_mention_range(by_severity: dict) -> float:
    """Spread of the macro-mention rate across the severity axis.

    Worth its own estimand: the rate is U-shaped in severity under every framing -- lowest
    at neutral, rising toward both extremes, because the macro block is salient when it is
    unusual in either direction. The TTC instruction COMPRESSES that spread, which is a
    second, independent signature of the instruction flattening the model's response to
    the macro block rather than reasoning through it."""
    if not by_severity:
        return 0.0
    rs = [v["macro_rate"] for v in by_severity.values()]
    return max(rs) - min(rs)


def validation_sample(n_per_cell: int = 10, seed: int = 4242,
                      subgrids=("full", "frontier")) -> list[dict]:
    """Tier-stratified sample of rationales with their automatic labels, for hand-coding.

    The paper must report the lexicons' accuracy against human labels rather than assert
    it. Export, hand-code the `macro_auto`/`ttc_auto` columns, and report agreement."""
    import random
    rng = random.Random(seed)
    cells: dict = defaultdict(list)
    for r in iter_rows(subgrids):
        cells[(r["model_key"], r["prompt_variant"], r.get("tier", "?"))].append(r)
    rows = []
    for key in sorted(cells):
        pool = cells[key]
        for r in rng.sample(pool, min(n_per_cell, len(pool))):
            c = classify(r["rationale"])
            rows.append({
                "model": r["model_key"], "variant": r["prompt_variant"],
                "tier": r.get("tier"), "macro_state": r.get("macro_state"),
                "rating": r.get("rating"),
                "macro_auto": int(c["macro"]), "ttc_auto": int(c["ttc"]),
                "macro_human": "", "ttc_human": "",
                "rationale": " ".join((r["rationale"] or "").split()),
            })
    return rows
